-- Least-privilege runtime account. Create the user separately with a vault-managed password.
grant create session to asbuilt_etl_app;
grant execute on etl_audit to asbuilt_etl_app;
grant insert on etl_issue to asbuilt_etl_app;
grant select on etl_daily_quality to asbuilt_etl_app;
