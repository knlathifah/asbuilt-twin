-- ETL audit schema for the as-built pipeline. Oracle 19c+.
-- Run as the schema owner; the pipeline connects as ASBUILT_ETL_APP, which only gets EXECUTE and INSERT.

create table etl_run (
  run_id            number generated always as identity primary key,
  sources           varchar2(4000) not null,
  features_total    number not null,
  features_published number,
  features_quarantined number,
  status            varchar2(10) default 'RUNNING' not null
                    constraint etl_run_status_ck check (status in ('RUNNING', 'PASSED', 'FAILED')),
  summary_json      clob constraint etl_run_summary_json_ck check (summary_json is json),
  started_at        timestamp with time zone default systimestamp not null,
  finished_at       timestamp with time zone
);

create table etl_issue (
  issue_id      number generated always as identity primary key,
  run_id        number not null references etl_run (run_id) on delete cascade,
  rule_code     varchar2(40) not null,
  severity      varchar2(10) not null constraint etl_issue_sev_ck check (severity in ('error', 'warning')),
  feature_class varchar2(64),
  source_ref    varchar2(255) not null,
  message       varchar2(1000) not null
);

create index etl_issue_run_ix on etl_issue (run_id, rule_code);

create or replace package etl_audit authid definer as
  procedure start_run (p_sources in varchar2, p_features_total in number, p_run_id out number);
  procedure finish_run (
    p_run_id      in number,
    p_published   in number,
    p_quarantined in number,
    p_status      in varchar2,
    p_summary     in clob
  );
end etl_audit;
/

create or replace package body etl_audit as
  procedure start_run (p_sources in varchar2, p_features_total in number, p_run_id out number) is
  begin
    insert into etl_run (sources, features_total)
    values (substr(p_sources, 1, 4000), p_features_total)
    returning run_id into p_run_id;
  end start_run;

  procedure finish_run (
    p_run_id      in number,
    p_published   in number,
    p_quarantined in number,
    p_status      in varchar2,
    p_summary     in clob
  ) is
  begin
    update etl_run
       set features_published   = p_published,
           features_quarantined = p_quarantined,
           status               = p_status,
           summary_json         = p_summary,
           finished_at          = systimestamp
     where run_id = p_run_id
       and status = 'RUNNING';

    if sql%rowcount = 0 then
      raise_application_error(-20001, 'run ' || p_run_id || ' is unknown or already finished');
    end if;
  end finish_run;
end etl_audit;
/

-- Trend view for dashboards: quarantine rate per day.
create or replace view etl_daily_quality as
select trunc(started_at) as run_day,
       count(*) as runs,
       sum(features_quarantined) / nullif(sum(features_total), 0) as quarantine_rate
  from etl_run
 where status <> 'RUNNING'
 group by trunc(started_at);
