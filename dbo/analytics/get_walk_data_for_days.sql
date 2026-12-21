select * from vitalx_walk where todays_date between (current_timestamp at time zone 'UTC')::date - make_interval(days => :days) and (current_timestamp at time zone 'UTC')::date
