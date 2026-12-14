from src.vitalx.service import get_last_seven_days_walk_data

walk_data_seven_days = get_last_seven_days_walk_data()
steps_walked = []
for x in walk_data_seven_days:
    steps_walked.append(x["steps_walked"])

print(int(sum(steps_walked) / len(steps_walked)))
