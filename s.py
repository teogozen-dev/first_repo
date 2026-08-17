from random import randint
from time import sleep


def main():
    print()
    print("Угадайте число от 1 до 100!")
    secret = randint(1, 100)
    count = 0

    while True: # Цикл идет пока число пользователя не равно секретному числу
        num = int(input("Введите число: "))
        count += 1
        if num == secret:
            for _ in range(5):
                print("Вы победили")
                print()
            break
        elif num > secret:
            print(f"Секретное число меньше {num}")
            count += 1
        else:
            print(f"Секретное число больше {num}")
            count += 1
    print(f"У вас заняло {count} попыток!\n")
    user_answer = input("Не хотите еще раз сыграть?: ")

    if user_answer == "Да" or user_answer == "да":
        print("Загружаем!")
        sleep(0.5)
        for j in range(1, 101):
            print(f"Процесс: {j}%")
        main()
    else:
        print("Пока!")
main()