SELECT 'pipeline_runs' AS table_name,
       COUNT(*) AS row_count,
       md5(string_agg(
           (to_jsonb(t) - 'dataset_type' - 'schema_id')::text,
           ',' ORDER BY id
       )) AS fingerprint
FROM pipeline_runs t

UNION ALL

SELECT 'court_activity', COUNT(*),
       md5(string_agg(to_jsonb(t)::text, ',' ORDER BY id))
FROM court_activity t

UNION ALL

SELECT 'court_performance', COUNT(*),
       md5(string_agg(to_jsonb(t)::text, ',' ORDER BY id))
FROM court_performance t

UNION ALL

SELECT 'quality_flags', COUNT(*),
       md5(string_agg(to_jsonb(t)::text, ',' ORDER BY id))
FROM quality_flags t

UNION ALL

SELECT 'anomalies', COUNT(*),
       md5(string_agg(to_jsonb(t)::text, ',' ORDER BY id))
FROM anomalies t

UNION ALL

SELECT 'validation_reports', COUNT(*),
       md5(string_agg((to_jsonb(t) - 'report_type' - 'configuration_hash')::text, ',' ORDER BY id))
FROM validation_reports t

UNION ALL

SELECT 'investigation_items', COUNT(*),
       md5(string_agg((to_jsonb(t) - 'raw_record_id')::text, ',' ORDER BY id))
FROM investigation_items t

ORDER BY table_name;
