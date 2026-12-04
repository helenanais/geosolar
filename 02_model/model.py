"""Multi-objective solar PV module supply model (Section 3.1, Eqs. 1 to 20)."""
from pyomo.core import Piecewise
from pyomo.environ import (ConcreteModel, Constraint, NonNegativeReals, Objective, Param, Set, UnitInterval,
                           Var, minimize, value)
from pyomo.opt import SolverFactory

EU = "Europe"
GW = 1e9  # W per GW

# components k in K: cell, aluminium frame, glass, junction box, backsheet, EVA, tabbing and stringing ribbon
COMPONENTS = ["cell", "af", "glass", "jb", "backsheet", "eva", "tsr"]
COMPONENT_PRICE = {"cell": "Cell (USD/W)", "af": "Aframe (USD/W)", "glass": "Glass (USD/W)", "jb": "JB (USD/W)",
                   "backsheet": "Backsheet(USD/W)", "eva": "EVA (USD/W)", "tsr": "Ribbon (USD/W)"}
COMPONENT_CONTAINER = {"cell": "Cells", "af": "Aluminium Frame", "glass": "Glass", "jb": "Junction Box",
                       "backsheet": "Backsheet", "eva": "EVA", "tsr": "TabbinStringingRibbons"}
ASSEMBLY = {"C_ELEC": "Electricity", "C_LAB": "Labor", "C_DEP": "Depreciation", "C_MAINT": "Maintenance",
            "C_OM": "Operating Margin", "C_RD": "RD SGA"}
THETA = 1.0  # theta_k, Eq. 15
HHI_BREAKPOINTS = [i / 10 for i in range(11)]  # piecewise linear (s_mod)^2, Section 3.1.3


def build_model(data):
    regions, costs, assembly = data["regions"], data["costs"], data["assembly"]
    containers, trade, weights = data["containers"], data["trade"], data["weights"]
    countries = list(next(iter(regions.values())).keys())
    capacity = regions["Production Capacity Module (GW)"]

    m = ConcreteModel()

    # sets
    m.E = Set(initialize=countries)
    m.I = Set(initialize=countries)
    m.J = Set(within=m.I, initialize=[EU] if EU in countries else [])
    m.K = Set(initialize=COMPONENTS)

    # parameters
    m.D = Param(m.I, initialize={i: regions["Demand (GW)"][i] * GW for i in regions["Demand (GW)"]},
                within=NonNegativeReals)
    m.Q_MOD = Param(m.E, initialize={e: capacity[e] * GW for e in capacity}, within=NonNegativeReals)
    m.Q_COMP = Param(m.E, initialize={e: v * GW for e, v in regions["Production Capacity Component (GW)"].items()},
                     within=NonNegativeReals)
    m.G_WGI = Param(m.E, initialize=regions["WGI"])
    total_capacity = sum(capacity[e] * GW for e in capacity)
    m.P_MOD = Param(m.E, initialize={e: capacity[e] * GW / total_capacity if total_capacity > 0 else 0
                                     for e in capacity}, within=NonNegativeReals)
    capacity_comp = regions["Production Capacity Component (GW)"]
    total_capacity_comp = sum(capacity_comp[e] * GW for e in capacity_comp)
    m.P_COMP = Param(m.E, initialize={e: capacity_comp[e] * GW / total_capacity_comp if total_capacity_comp > 0
                                      else 0 for e in capacity_comp}, within=NonNegativeReals)
    m.C_MOD = Param(m.E, initialize=costs["Avg Module Prices (USD/W)"], within=NonNegativeReals)
    m.C_COMP = Param(m.K, m.E, initialize={(k, e): v for k in COMPONENTS
                                           for e, v in costs[COMPONENT_PRICE[k]].items()},
                     within=NonNegativeReals)
    for name, column in ASSEMBLY.items():
        m.add_component(name, Param(m.J, initialize=assembly[column], within=NonNegativeReals))
    m.TAU = Param(m.E, m.I, initialize=trade["Trade Tariff (%)"], within=NonNegativeReals, default=0)
    m.C_LOG = Param(m.E, m.I, initialize=lambda m, e, i: (trade["LogisticsLow"].get((e, i), 0)
                                                           + trade["LogisticsHigh"].get((e, i), 0)) / 2,
                    within=NonNegativeReals)
    m.C_CONT_COMP = Param(m.K, initialize={k: containers[COMPONENT_CONTAINER[k]] for k in COMPONENTS},
                          within=NonNegativeReals)
    m.C_CONT_MOD = Param(initialize=containers["Module"], within=NonNegativeReals)
    m.P_PREM = Param(m.I, initialize=costs["Max Premium (USD/W)"], within=NonNegativeReals, mutable=True)
    m.U_UTIL = Param(m.E, initialize=regions["Utilization Rate Max"], within=NonNegativeReals)
    m.U_c = Param(m.E, initialize=weights["U1 2024"], within=NonNegativeReals)
    m.U_g = Param(m.E, initialize=weights["U2 2024"], within=NonNegativeReals)
    m.U_s = Param(m.E, initialize=weights["U3 2024"], within=NonNegativeReals)

    # decision variables
    m.u_util = Var(m.E, within=UnitInterval)
    m.q_prod = Var(m.E, within=NonNegativeReals, initialize=0)
    m.q_imp = Var(m.E, m.I, initialize=0, within=NonNegativeReals)
    m.q_asm = Var(m.J, initialize=0, within=NonNegativeReals)
    m.q_comp = Var(m.K, m.E, m.J, initialize=0, within=NonNegativeReals)

    # auxiliary variables
    m.c = Var(m.I, initialize=0, within=NonNegativeReals)
    m.c_imp = Var(m.E, m.I, initialize=0, within=NonNegativeReals)
    m.c_asm = Var(m.J, initialize=0, within=NonNegativeReals)
    m.c_comp = Var(m.J, initialize=0, within=NonNegativeReals)
    m.g = Var(m.I, initialize=0, within=NonNegativeReals)
    m.g_mod = Var(m.E, m.I, initialize=0, within=NonNegativeReals)
    m.g_comp = Var(m.K, m.E, m.J, initialize=0, within=NonNegativeReals)
    m.s = Var(m.I, initialize=0, within=NonNegativeReals)
    m.hhi = Var(m.I, initialize=0, within=NonNegativeReals)
    m.s_mod = Var(m.E, m.I, bounds=(0, 1))
    m.s_mod_sq = Var(m.E, m.I, initialize=0, within=NonNegativeReals)

    # Eq. 13
    m.demand = Constraint(m.I, rule=lambda m, i: m.D[i] == sum(m.q_imp[e, i] for e in m.E))

    # Eq. 14
    m.eu_assembly = Constraint(m.J, rule=lambda m, j: m.q_asm[j] == m.q_imp[EU, EU])

    # Eq. 3
    def supply_cost(m, i):
        if i in m.J:
            return m.c[i] == sum(m.c_imp[e, i] for e in m.E if e != i) + m.c_asm[i]
        return m.c[i] == sum(m.c_imp[e, i] for e in m.E)
    m.supply_cost = Constraint(m.I, rule=supply_cost)

    # Eq. 9
    m.risk = Constraint(m.I, rule=lambda m, i: m.g[i] == sum(m.g_mod[e, i] for e in m.E))

    # Eq. 10
    def risk_module(m, e, i):
        if e == i:
            return Constraint.Skip
        return m.g_mod[e, i] == m.G_WGI[e] * m.P_MOD[e] * m.q_imp[e, i]
    m.risk_module = Constraint(m.E, m.I, rule=risk_module)

    # Risk of component imports. It is not part of the objective (Eq. 9 covers modules only). Removing it changes
    # the column order of the LP and with it which of several optimal solutions the solver returns in the
    # single-objective runs (Eq. 2), so it is kept to reproduce the published results exactly.
    def risk_component(m, k, e, j):
        if e == j:
            return Constraint.Skip
        return m.g_comp[k, e, j] == m.G_WGI[e] * m.P_COMP[e] * m.q_comp[k, e, j]
    m.risk_component = Constraint(m.K, m.E, m.J, rule=risk_component)

    # (s_mod)^2 as piecewise linear function with SOS2, Section 3.1.3
    m.s_mod_sq_pw = Piecewise(m.E, m.I, m.s_mod_sq, m.s_mod, pw_pts=HHI_BREAKPOINTS,
                              f_rule=lambda m, e, i, x: x ** 2, pw_constr_type="EQ", pw_repn="SOS2")

    # Eq. 12
    m.share = Constraint(m.E, m.I, rule=lambda m, e, i: m.q_imp[e, i] == m.s_mod[e, i] * m.D[i])

    # Eq. 11 (in two steps, s_i = hhi_i, for the same reason as the component risk above)
    m.concentration = Constraint(m.I, rule=lambda m, i: m.hhi[i] == sum(m.s_mod_sq[e, i] for e in m.E if e != i))
    m.concentration_total = Constraint(m.I, rule=lambda m, i: m.s[i] == m.hhi[i])

    # Eqs. 4, 5 and 6
    def import_cost(m, e, i):
        if e == EU and i == EU:
            return m.c_imp[e, i] == 0
        if e == i:
            return m.c_imp[e, i] == m.C_MOD[e] * (1 - m.P_PREM[i]) * m.q_imp[e, i]
        price = m.C_MOD[e]
        return m.c_imp[e, i] == (price + price * m.TAU[e, i] + m.C_LOG[e, i] / m.C_CONT_MOD) * m.q_imp[e, i]
    m.import_cost = Constraint(m.E, m.I, rule=import_cost)

    # Eq. 7
    def assembly_cost(m, j):
        process = m.C_ELEC[j] + m.C_LAB[j] + m.C_DEP[j] + m.C_OM[j] + m.C_MAINT[j] + m.C_RD[j]
        return m.c_asm[j] == (process * m.q_asm[j] + m.c_comp[j]) * (1 - m.P_PREM[EU])
    m.assembly_cost = Constraint(m.J, rule=assembly_cost)

    # Eq. 8
    def component_cost(m, j):
        return m.c_comp[j] == sum(
            sum((m.C_COMP[k, e] + m.TAU[e, j] * m.C_COMP[k, e] + m.C_LOG[e, j] / m.C_CONT_COMP[k]) * m.q_comp[k, e, j]
                for k in m.K)
            for e in m.E)
    m.component_cost = Constraint(m.J, rule=component_cost)

    # Eq. 16
    m.production = Constraint(m.E, rule=lambda m, e: m.q_prod[e] == m.u_util[e] * m.Q_MOD[e])

    # Eq. 17 (with Eq. 14, it also bounds EU assembly by its capacity, Eq. 20)
    m.export_limit = Constraint(m.E, rule=lambda m, e: sum(m.q_imp[e, i] for i in m.I) <= m.q_prod[e])

    # Eq. 18
    m.utilization_min = Constraint(m.E, rule=lambda m, e: m.u_util[e] >= 0)
    m.utilization_max = Constraint(m.E, rule=lambda m, e: m.u_util[e] <= m.U_UTIL[e])

    # Eq. 15
    m.component_balance = Constraint(m.K, m.J, rule=lambda m, k, j:
                                     sum(m.q_comp[k, e, j] for e in m.E) == THETA * m.q_asm[j])

    # Eq. 19
    m.component_capacity = Constraint(m.K, m.E, rule=lambda m, k, e:
                                      sum(m.q_comp[k, e, j] for j in m.J) <= m.Q_COMP[e])
    return m


def solve_model(m, solver="gurobi"):
    """Single-objective runs for the Utopia and Nadir points, then the weighted objective (Eqs. 1 and 2)."""
    objectives = {"Cost": m.c, "Risk": m.g, "Concentration": m.s}
    values = {}
    for target, var in objectives.items():
        m.single_objective = Objective(expr=sum(var[i] for i in m.I), sense=minimize)
        SolverFactory(solver).solve(m)
        for o, x in objectives.items():
            values[target, o] = value(m.single_objective) if o == target else sum(value(x[i]) for i in m.I)
        m.del_component(m.single_objective)

    scale, eps = GW, 1e-9
    span = {}
    for o in objectives:
        points = [values[t, o] / scale for t in objectives]
        span[o] = max(points) - min(points)

    m.objective = Objective(rule=lambda m: sum(
        (m.U_c[i] / max(span["Cost"], eps)) * (m.c[i] / scale)
        + (m.U_g[i] / max(span["Risk"], eps)) * (m.g[i] / scale)
        + (m.U_s[i] / max(span["Concentration"], eps)) * (m.s[i] / scale)
        for i in m.I), sense=minimize)
    SolverFactory(solver).solve(m)
    return m
