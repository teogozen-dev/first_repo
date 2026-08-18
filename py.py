from random import randint

def main():
    print("Угадай число!")
    try:
        first_number = int(input("Введите число от которого начнется замешавание: "))
        last_number = int(input("Введите конец числа: "))
        user_attempts = int(input("Сколько будет у вас попыток?"))
    except ValueError:
        print("Ошибка, введите число!")
    secret_num = randint(first_number, last_number)
    print(f"Число загадано! от {first_number} до {last_number}\n")
    while user_attempts > 0:
        try:
            user_num = int(input("Число: "))
        except ValueError:
            print("Ошибка, введите число!")
            continue
        if user_num == secret_num:
            for i in range(3):
                print(i, "- Вы выйграли!")
            user_attempts -= 1
            break
        elif user_num > secret_num:
            print(f"Секретное число меньше {user_num}")
            user_attempts -= 1
            print(f"Осталось {user_attempts} попыток")
        else:
            print(f"Секретное число больше {user_num}")
            user_attempts -= 1
            print(f"Осталось {user_attempts} попыток")
    print(f"Итого: осталось {user_attempts} попыток")
if __name__ == "__main__":
    main()

    