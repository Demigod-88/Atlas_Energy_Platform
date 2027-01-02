CREATE SCHEMA IF NOT EXISTS wellops;
CREATE SCHEMA IF NOT EXISTS cmms;
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS obs;

CREATE TABLE IF NOT EXISTS wellops.phase_catalog (
    phase_code text PRIMARY KEY,
    phase_name text NOT NULL,
    category text NOT NULL CHECK (category IN ('DRILLING','COMPLETION')),
    sequence_no smallint NOT NULL UNIQUE,
    applies_to_types text[] NOT NULL
);
CREATE TABLE IF NOT EXISTS wellops.campaign (
    campaign_id text PRIMARY KEY,
    campaign_name text NOT NULL,
    field_id text NOT NULL,
    primary_drillship_id text NOT NULL,
    planned_start_date date NOT NULL,
    planned_end_date date NOT NULL,
    actual_start_date date,
    actual_end_date date,
    planned_well_count integer NOT NULL,
    status text NOT NULL
);
CREATE TABLE IF NOT EXISTS wellops.well (
    well_id text PRIMARY KEY,
    field_id text NOT NULL,
    campaign_id text NOT NULL REFERENCES wellops.campaign(campaign_id),
    sequence_in_campaign smallint NOT NULL,
    well_name text NOT NULL UNIQUE,
    well_type text NOT NULL CHECK (well_type IN ('OP','GP','WI','GI')),
    completion_design text NOT NULL,
    zone_count smallint NOT NULL CHECK (zone_count BETWEEN 1 AND 3),
    target_depth_m integer NOT NULL,
    planned_first_rate_date date,
    actual_first_rate_date date,
    planned_initial_rate numeric(18,3) NOT NULL,
    rate_unit text NOT NULL,
    status text NOT NULL,
    UNIQUE(campaign_id, sequence_in_campaign)
);
CREATE TABLE IF NOT EXISTS wellops.well_phase_plan (
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    planned_hours_p10 numeric(12,2) NOT NULL,
    planned_hours_p50 numeric(12,2) NOT NULL,
    planned_hours_p90 numeric(12,2) NOT NULL,
    planned_start_ts timestamp NOT NULL,
    planned_end_ts timestamp NOT NULL,
    planned_drillship_id text NOT NULL,
    plan_version integer NOT NULL,
    PRIMARY KEY(well_id, phase_code, plan_version)
);
CREATE TABLE IF NOT EXISTS wellops.phase_execution (
    phase_execution_id text PRIMARY KEY,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    drillship_id text NOT NULL,
    status text NOT NULL,
    actual_start_ts timestamp NOT NULL,
    actual_end_ts timestamp NOT NULL,
    actual_hours numeric(12,2) NOT NULL,
    npt_hours numeric(12,2) NOT NULL,
    last_updated_ts timestamp NOT NULL,
    UNIQUE(well_id, phase_code)
);
CREATE TABLE IF NOT EXISTS wellops.daily_report (
    report_id text PRIMARY KEY,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    report_date date NOT NULL,
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    report_type text NOT NULL,
    depth_md_m numeric(12,1),
    activity_code text,
    activity_hours numeric(12,2) NOT NULL,
    activity_state text,
    state_detail text,
    summary_text text
);
CREATE TABLE IF NOT EXISTS wellops.npt_event (
    npt_id text PRIMARY KEY,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    drillship_id text NOT NULL,
    start_ts timestamp NOT NULL,
    end_ts timestamp NOT NULL,
    hours numeric(12,2) NOT NULL,
    cause_category text NOT NULL,
    description text,
    equipment_id text
);
CREATE TABLE IF NOT EXISTS wellops.well_rig_assignment (
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    drillship_id text NOT NULL,
    from_ts timestamp NOT NULL,
    to_ts timestamp NOT NULL,
    reason text NOT NULL,
    PRIMARY KEY(well_id, from_ts)
);
CREATE TABLE IF NOT EXISTS wellops.afe_phase_cost (
    afe_id text NOT NULL,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    cost_category text NOT NULL,
    afe_amount_usd numeric(18,2) NOT NULL,
    planned_hours numeric(12,2),
    planned_rate_usd_hr numeric(12,2),
    PRIMARY KEY(afe_id, phase_code, cost_category)
);
CREATE TABLE IF NOT EXISTS wellops.afe_header_revision (
    afe_id text NOT NULL,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    revision_no integer NOT NULL,
    revision_date date NOT NULL,
    approved_amount_usd numeric(18,2) NOT NULL,
    revision_type text NOT NULL,
    reason text,
    PRIMARY KEY(afe_id, revision_no)
);
CREATE TABLE IF NOT EXISTS wellops.wce_snapshot (
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    cost_category text NOT NULL,
    snapshot_date date NOT NULL,
    snapshot_seq smallint NOT NULL,
    wce_amount_usd numeric(18,2) NOT NULL,
    well_pct_complete numeric(5,2) NOT NULL,
    PRIMARY KEY(well_id, phase_code, cost_category, snapshot_seq)
);
CREATE TABLE IF NOT EXISTS wellops.actual_spend (
    posting_id text PRIMARY KEY,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    phase_code text NOT NULL REFERENCES wellops.phase_catalog(phase_code),
    cost_category text NOT NULL,
    posting_date date NOT NULL,
    amount_usd numeric(18,2) NOT NULL,
    hours numeric(12,2),
    rate_usd_hr numeric(12,2)
);
CREATE TABLE IF NOT EXISTS wellops.injectivity_test (
    test_id text NOT NULL,
    well_id text NOT NULL REFERENCES wellops.well(well_id),
    zone_no smallint NOT NULL,
    test_date date NOT NULL,
    step_no smallint NOT NULL,
    injection_rate_sm3d numeric(18,3) NOT NULL,
    pressure_bar numeric(12,3) NOT NULL,
    injectivity_index numeric(18,6) NOT NULL,
    PRIMARY KEY(test_id, step_no)
);

CREATE TABLE IF NOT EXISTS cmms.equipment (
    equipment_id text PRIMARY KEY,
    drillship_id text NOT NULL,
    equipment_type text NOT NULL,
    install_date date NOT NULL,
    source_unit_ref text
);
CREATE TABLE IF NOT EXISTS cmms.technicians (
    technician_id text PRIMARY KEY,
    technician_name text NOT NULL,
    trade text NOT NULL
);
CREATE TABLE IF NOT EXISTS cmms.fault_codes (
    fault_code_id text PRIMARY KEY,
    fault_code text NOT NULL UNIQUE,
    description text NOT NULL
);
CREATE TABLE IF NOT EXISTS cmms.work_orders (
    work_order_id text PRIMARY KEY,
    equipment_id text NOT NULL REFERENCES cmms.equipment(equipment_id),
    drillship_id text NOT NULL,
    wo_type text NOT NULL,
    priority text NOT NULL,
    opened_at timestamp NOT NULL,
    closed_at timestamp,
    status text NOT NULL,
    technician_id text REFERENCES cmms.technicians(technician_id),
    fault_code_id text REFERENCES cmms.fault_codes(fault_code_id),
    linked_npt_id text
);

CREATE TABLE IF NOT EXISTS obs.pipeline_runs (
    pipeline_run_id bigserial PRIMARY KEY,
    run_id text NOT NULL,
    dag_id text NOT NULL,
    task_id text NOT NULL,
    start_ts timestamptz NOT NULL,
    end_ts timestamptz,
    status text NOT NULL,
    rows_in bigint,
    rows_out bigint,
    details jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS ix_pipeline_runs_dag_start ON obs.pipeline_runs(dag_id, start_ts DESC);

CREATE TABLE IF NOT EXISTS obs.dq_results (
    dq_result_id bigserial PRIMARY KEY,
    dataset text NOT NULL,
    layer text NOT NULL,
    check_name text NOT NULL,
    observed text,
    threshold text,
    status text NOT NULL,
    checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS obs.freshness (
    source text PRIMARY KEY,
    last_event_ts timestamptz,
    expected_interval_seconds integer,
    lag_seconds integer,
    status text NOT NULL,
    checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS obs.alerts (
    alert_id text PRIMARY KEY,
    alert_type text NOT NULL,
    entity_id text,
    severity text NOT NULL,
    event_ts timestamptz NOT NULL,
    detected_ts timestamptz NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE IF NOT EXISTS obs.alert_staging (
    alert_id text NOT NULL,
    alert_type text NOT NULL,
    entity_id text,
    severity text NOT NULL,
    event_ts timestamptz NOT NULL,
    detected_ts timestamptz NOT NULL,
    details text NOT NULL DEFAULT '{}'
);
ALTER TABLE obs.alert_staging
ALTER COLUMN details TYPE text USING details::text;
CREATE OR REPLACE FUNCTION obs.upsert_alert_from_staging()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO obs.alerts (
        alert_id, alert_type, entity_id, severity, event_ts, detected_ts, details
    )
    VALUES (
        NEW.alert_id, NEW.alert_type, NEW.entity_id, NEW.severity,
        NEW.event_ts, NEW.detected_ts, NEW.details::jsonb
    )
    ON CONFLICT (alert_id) DO NOTHING;

    IF NEW.details::jsonb ? 'well_event_key'
       AND NEW.details::jsonb ? 'detection_lead_time_minutes'
    THEN
        UPDATE gold.fact_well_event
        SET detection_lead_time_minutes = GREATEST(
            COALESCE(detection_lead_time_minutes, -1e100),
            (NEW.details::jsonb ->> 'detection_lead_time_minutes')::numeric
        )
        WHERE well_event_key = NEW.details::jsonb ->> 'well_event_key';
    END IF;

    RETURN NULL;
END;
$$;
DROP TRIGGER IF EXISTS trg_upsert_alert_from_staging ON obs.alert_staging;
CREATE TRIGGER trg_upsert_alert_from_staging
BEFORE INSERT ON obs.alert_staging
FOR EACH ROW
EXECUTE FUNCTION obs.upsert_alert_from_staging();

CREATE TABLE IF NOT EXISTS obs.replay_runs (
    replay_run_id text PRIMARY KEY,
    replay_type text NOT NULL,
    entity_id text NOT NULL,
    started_at timestamptz NOT NULL,
    ended_at timestamptz,
    status text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE IF NOT EXISTS obs.incidents (
    incident_id text PRIMARY KEY,
    title text NOT NULL,
    started_at timestamptz NOT NULL,
    detected_at timestamptz,
    resolved_at timestamptz,
    time_to_detect_seconds bigint,
    time_to_resolve_seconds bigint,
    postmortem_path text
);
ALTER TABLE obs.incidents ADD COLUMN IF NOT EXISTS cause text;
ALTER TABLE obs.incidents ADD COLUMN IF NOT EXISTS remediation text;
