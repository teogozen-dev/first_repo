n, n1 = int(input()), int(input())
total = 0
total_max = 0
leader = 0
for i in range(n, n1 + 1):
    total = 0
    for j in range(1, n1 + 1):
        if i % j == 0:
            total += j
    if total >= total_max:
        total_max = total
        leader = i
print(leader, end=" ")
print(total_max)