with open('dashboard/pages/builds.py', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    '_select_best(gpus, remaining, {cpu["name"], mb["name"]})',
    '_select_best_by_criterion(gpus, remaining, {cpu["name"], mb["name"]}, criterion=optimization_criterion)'
)
content = content.replace(
    '_select_best(rams, remaining, {cpu["name"], mb["name"], gpu["name"]})',
    '_select_best_by_criterion(rams, remaining, {cpu["name"], mb["name"], gpu["name"]}, criterion=optimization_criterion)'
)
content = content.replace(
    '_select_best(cases, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"]})',
    '_select_best_by_criterion(cases, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"]}, criterion=optimization_criterion)'
)
content = content.replace(
    '_select_best(coolers, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"]})',
    '_select_best_by_criterion(coolers, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"]}, criterion=optimization_criterion)'
)
content = content.replace(
    '_select_best(psus, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"], cooler["name"]})',
    '_select_best_by_criterion(psus, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"], cooler["name"]}, criterion=optimization_criterion)'
)
content = content.replace(
    '_select_best(storages, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"], cooler["name"], psu["name"]})',
    '_select_best_by_criterion(storages, remaining, {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"], cooler["name"], psu["name"]}, criterion=optimization_criterion)'
)

with open('dashboard/pages/builds.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')