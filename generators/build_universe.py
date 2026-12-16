"""One command to build and write every table generated so far."""
from generators.campaigns import build_campaigns
from generators.config import load_config
from generators.costs import build_costs
from generators.ddr import build_daily_reports
from generators.engines import build_engines
from generators.execution import build_execution
from generators.operations import build_operations
from generators.plans import build_plans
from generators.post_delivery import build_post_delivery
from generators.rates import build_rates
from generators.reference import build_all_reference
from generators.wells import build_wells
from generators.writer import write_table


def build_universe(cfg=None):
    cfg = cfg or load_config()
    campaigns = build_campaigns(cfg)
    wells = build_wells(cfg, campaigns)
    plans = build_plans(cfg, campaigns=campaigns, wells=wells)
    engines = build_engines(cfg)
    execution = build_execution(cfg, plan_tables=plans, engine_tables=engines)
    reports = build_daily_reports(cfg, execution=execution)
    costs = build_costs(cfg, plan_tables=plans, execution_tables=execution)
    post_delivery = build_post_delivery(cfg, plan_tables=plans, execution_tables=execution)
    operations = build_operations(cfg, execution_tables=execution, plan_tables=engines)
    rates = build_rates(cfg, plan_tables=plans, execution_tables=execution)
    tables = dict(build_all_reference())
    tables.update(plans)
    tables.update(engines)
    tables.update(execution)          # execution adds actual dates and status to campaign_master / well_master
    tables.update(reports)
    tables.update(costs)
    tables.update(post_delivery)
    tables.update(operations)
    tables.update(rates)
    return tables


def main():
    for name, rows in build_universe().items():
        print(f"{name}: {len(rows):,} rows -> {write_table(name, rows)}")


if __name__ == "__main__":
    main()
