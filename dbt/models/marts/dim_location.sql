-- Keep the configured city coordinates stable even if the provider rounds its grid points.
select *
from (values
    ('hamburg', 'Hamburg', 53.55, 9.99),
    ('berlin', 'Berlin', 52.52, 13.41),
    ('munich', 'München', 48.14, 11.58)
) as locations(location_id, city, requested_latitude, requested_longitude)
