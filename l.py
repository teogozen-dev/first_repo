num = int(input()) + 1

for i in range(1, num // 2 + 1):
    for j in range(i):
        print("*", end="")
    print()
for l in range(i - 1, -1, -1):
    for s in range(l):
        print("*", end="")
    print()