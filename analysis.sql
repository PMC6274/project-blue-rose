-- Use with the release database. These are record counts.
SELECT agency, count(*) AS records, sum(declared_objects) AS files
FROM records GROUP BY agency ORDER BY records DESC;

SELECT substr(reported_date,1,4) AS year, count(*) AS all_reports,
       sum(date_check = 'match') AS agreeing_dates
FROM records WHERE agency='FAA' AND reported_date IS NOT NULL
GROUP BY year ORDER BY year;

SELECT naid, title_date, reported_date, reported_area, catalog_url
FROM records WHERE date_check='conflict' ORDER BY reported_date;

SELECT r.naid, o.filename, o.bytes, o.bundle_bytes, s.bundle_url, o.bundle_member
FROM records r JOIN objects o USING(naid) JOIN sources s USING(series_id)
WHERE o.size_conflict=1 OR o.url IS NULL;
