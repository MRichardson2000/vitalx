select * from vitalx_walk where todays_date between (current_timestamp at time zone 'UTC')::date - interval '7 days' and (current_timestamp at time zone 'UTC')::date
