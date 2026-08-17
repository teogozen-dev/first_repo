#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import itertools
import string
import hashlib
import time
import sys
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from functools import partial

# ------------------------------ 1. НАСТРОЙКИ --------------------------------
FULL_CHARSET = string.ascii_lowercase + string.ascii_uppercase + string.digits + string.punctuation
COMMON_SUFFIXES = ['', '123', '2024', '2025', '2026', '!', '@', '#', '$', '%', '!@#', '123!', '2024!', '?', '*']
COMMON_PREFIXES = ['', '!', '@', '#', '$', '%', '?']
SEPARATORS = ['', '.', '-', '_', ' ', '']
LEET_MAP = {
    'a': '@', 'e': '3', 'o': '0', 's': '$', 'i': '1', 't': '7', 'l': '1',
    'z': '2', 'g': '9', 'b': '8', 'c': '(', 'r': '2'
}
# Фиксированный размер чанка для полного перебора (количество комбинаций на один процесс)
BRUTEFORCE_CHUNK_SIZE = 500_000  # 500 тыс. – баланс между памятью и количеством задач

# ------------------------------ 2. ГЛОБАЛЬНЫЕ ФУНКЦИИ ДЛЯ МНОГОПРОЦЕССОРНОСТИ ---
def index_to_sequence(idx: int, alphabet: str) -> str:
    """Преобразует числовой индекс в строку из заданного алфавита (нумерация всех длин)."""
    if idx == 0:
        return alphabet[0]
    base = len(alphabet)
    chars = []
    while idx > 0:
        idx -= 1
        chars.append(alphabet[idx % base])
        idx //= base
    return ''.join(reversed(chars))

def bruteforce_worker(start_idx: int, count: int, charset: str,
                      target: str, target_type: str, hash_alg: str = None) -> str:
    """
    Генерирует count комбинаций, начиная с start_idx, и проверяет их.
    Возвращает найденную строку или None.
    """
    if target_type == 'plain':
        for i in range(start_idx, start_idx + count):
            cand = index_to_sequence(i, charset)
            if cand == target:
                return cand
    else:
        # хэш-режим
        if hash_alg:
            hfunc = hashlib.new(hash_alg)
        else:
            hfunc = hashlib.md5  # fallback
        for i in range(start_idx, start_idx + count):
            cand = index_to_sequence(i, charset)
            if hfunc(cand.encode()).hexdigest() == target:
                return cand
    return None

# ------------------------------ 3. ФУНКЦИИ ГЕНЕРАЦИИ МУТАЦИЙ --------------
def leet_variants(word: str) -> list:
    variants = [word]
    for i, ch in enumerate(word):
        if ch in LEET_MAP:
            new_word = word[:i] + LEET_MAP[ch] + word[i+1:]
            variants.append(new_word)
    full_leet = ''.join(LEET_MAP.get(ch, ch) for ch in word)
    if full_leet != word:
        variants.append(full_leet)
    return list(set(variants))

def case_variants(word: str) -> list:
    res = [word.lower(), word.upper(), word.capitalize()]
    if len(word) > 1:
        res.append(word[0].lower() + word[1:].upper())
    return list(set(res))

def generate_from_three_words(word1: str, word2: str, word3: str) -> list:
    candidates = set()
    words = [w.strip() for w in (word1, word2, word3) if w.strip()]
    if not words:
        return []

    # Перестановки из 1..3 слов
    for r in range(1, len(words)+1):
        for perm in itertools.permutations(words, r):
            base = ''.join(perm)
            candidates.add(base)
            for sep in SEPARATORS:
                if sep:
                    candidates.add(sep.join(perm))
            for pref in COMMON_PREFIXES:
                for suf in COMMON_SUFFIXES:
                    candidates.add(pref + base + suf)
                    for sep in SEPARATORS:
                        if sep:
                            candidates.add(pref + sep.join(perm) + suf)

    # Леет-замены для каждого слова
    leet_options = [leet_variants(w) for w in words]
    for combo in itertools.product(*leet_options):
        for perm in itertools.permutations(combo, len(combo)):
            base = ''.join(perm)
            candidates.add(base)
            for sep in SEPARATORS:
                if sep:
                    candidates.add(sep.join(perm))
            for pref in COMMON_PREFIXES:
                for suf in COMMON_SUFFIXES:
                    candidates.add(pref + base + suf)
                    for sep in SEPARATORS:
                        if sep:
                            candidates.add(pref + sep.join(perm) + suf)

    # Дублирование
    for w in words:
        for mult in (2, 3):
            dup = w * mult
            candidates.add(dup)
            for pref in COMMON_PREFIXES:
                for suf in COMMON_SUFFIXES:
                    candidates.add(pref + dup + suf)

    # Год (если одно из слов – 4 цифры)
    years = [w for w in words if w.isdigit() and len(w) == 4]
    other_words = [w for w in words if not (w.isdigit() and len(w) == 4)]
    for year in years:
        for other in other_words:
            candidates.add(year + other)
            candidates.add(other + year)
            for sep in SEPARATORS:
                if sep:
                    candidates.add(year + sep + other)
                    candidates.add(other + sep + year)
            for pref in COMMON_PREFIXES:
                for suf in COMMON_SUFFIXES:
                    candidates.add(pref + year + other + suf)
                    candidates.add(pref + other + year + suf)

    # Варианты регистра для всех полученных строк
    final = set()
    for cand in candidates:
        final.update(case_variants(cand))
        for sep in SEPARATORS:
            if sep and sep in cand:
                parts = cand.split(sep)
                # капитализация каждого сегмента
                new_parts = [p.capitalize() for p in parts]
                final.add(sep.join(new_parts))
                new_parts = [p.upper() for p in parts]
                final.add(sep.join(new_parts))
                new_parts = [p.lower() for p in parts]
                final.add(sep.join(new_parts))
    return list(final - {''})

# ------------------------------ 4. ФУНКЦИИ ПРОВЕРКИ ДЛЯ СЛОВАРЯ ------------
def check_chunk_plain(chunk: list, target: str) -> str:
    for cand in chunk:
        if cand == target:
            return cand
    return None

def check_chunk_hash(chunk: list, target_hash: str, hash_alg: str) -> str:
    hfunc = hashlib.new(hash_alg)
    for cand in chunk:
        if hfunc(cand.encode()).hexdigest() == target_hash:
            return cand
    return None

# ------------------------------ 5. ОСНОВНОЙ КЛАСС --------------------------
class HumanBruteforce:
    def __init__(self, target, target_type='plain', word1='', word2='', word3='',
                 extra_dict=None, charset=None, max_len=6, processes=None):
        self.target = target
        self.target_type = target_type  # 'plain' или название хэш-алгоритма
        self.word1 = word1
        self.word2 = word2
        self.word3 = word3
        self.extra_dict = extra_dict or []
        self.charset = charset or FULL_CHARSET
        self.max_len = max_len
        self.processes = processes or mp.cpu_count()
        self.start_time = None
        self.hash_alg = target_type if target_type in ('md5','sha1','sha256') else None

    def _generate_dict(self) -> list:
        dict_set = set()
        if self.word1 or self.word2 or self.word3:
            dict_set.update(generate_from_three_words(self.word1, self.word2, self.word3))
        if self.extra_dict:
            dict_set.update(self.extra_dict)
        result = list(dict_set)
        result.sort(key=len)
        return result

    def _run_dict_attack(self, dictionary: list) -> str:
        if not dictionary:
            return None
        print(f"[MrLaURa] Сгенерировано {len(dictionary):,} уникальных паролей.")
        chunk_size = max(1, len(dictionary) // (self.processes * 2))
        chunks = [dictionary[i:i+chunk_size] for i in range(0, len(dictionary), chunk_size)]
        print(f"[MrLaURa] Разбито на {len(chunks)} чанков, используем {self.processes} процессов.")

        with ProcessPoolExecutor(max_workers=self.processes) as executor:
            if self.target_type == 'plain':
                check_func = partial(check_chunk_plain, target=self.target)
            else:
                check_func = partial(check_chunk_hash, target_hash=self.target, hash_alg=self.target_type)
            futures = [executor.submit(check_func, chunk) for chunk in chunks]
            for future in futures:
                res = future.result()
                if res:
                    return res
        return None

    def _run_bruteforce(self) -> str:
        """Полный перебор с использованием глобальной функции bruteforce_worker."""
        base = len(self.charset)
        total = sum(base ** l for l in range(1, self.max_len + 1))
        print(f"[MrLaURa] Запуск полного перебора до длины {self.max_len}...")
        print(f"[MrLaURa] Всего комбинаций: {total:,}")

        # Формируем задачи (start_idx, count) с фиксированным размером чанка
        tasks = []
        start = 0
        chunk_size = BRUTEFORCE_CHUNK_SIZE
        while start < total:
            count = min(chunk_size, total - start)
            tasks.append((start, count))
            start += count
        print(f"[MrLaURa] Создано {len(tasks)} задач, размер чанка: {chunk_size:,} комбинаций.")

        with ProcessPoolExecutor(max_workers=self.processes) as executor:
            futures = []
            for st, cnt in tasks:
                # Передаём все нужные параметры в глобальную функцию
                future = executor.submit(bruteforce_worker, st, cnt, self.charset,
                                         self.target, self.target_type, self.hash_alg)
                futures.append(future)
            for future in futures:
                res = future.result()
                if res:
                    return res
        return None

    def run(self):
        self.start_time = time.time()
        print(f"[MrLaURa] Запуск атаки нацеленной на человека. Цель: {str(self.target)[:10]}...")
        dictionary = self._generate_dict()
        result = self._run_dict_attack(dictionary)
        if result:
            elapsed = time.time() - self.start_time
            print(f"[MrLaURa] УСПЕХ (словарь) -> {result}, время {elapsed:.2f} сек")
            return result

        print("[MrLaURa] Словарь не дал результата, переходим к полному перебору...")
        result = self._run_bruteforce()
        elapsed = time.time() - self.start_time
        if result:
            print(f"[MrLaURa] УСПЕХ (брутфорс) -> {result}, время {elapsed:.2f} сек")
        else:
            print(f"[MrLaURa] НЕ НАЙДЕН за {elapsed:.2f} сек")
        return result

# ------------------------------ 6. ТОЧКА ВХОДА ----------------------------
def main():
    print("[MrLaURa] Human‑Targeted Bruteforce Engine v3.1 (исправлен Pickling)")
    w1 = input("Слово 1: ").strip()
    w2 = input("Слово 2: ").strip()
    w3 = input("Слово 3: ").strip()
    if not (w1 or w2 or w3):
        print("[MrLaURa] Слова не введены, использую тестовые: 'ivanov', 'moscow', '1985'")
        w1, w2, w3 = 'ivanov', 'moscow', '1985'

    target_input = input("Введите пароль (или хэш) для взлома: ").strip()
    if not target_input:
        print("[MrLaURa] Пустой ввод, использую тестовый пароль 'IvanovMoscow1985'")
        target_input = 'IvanovMoscow1985'

    type_choice = input("Тип цели (plain/hash, по умолчанию plain): ").strip().lower() or "plain"
    if type_choice.startswith('h'):
        hash_alg = input("Алгоритм хэша (md5/sha1/sha256, по умолчанию md5): ").strip().lower() or "md5"
        target_type = hash_alg
    else:
        target_type = 'plain'

    max_len_str = input("Максимальная длина для полного перебора (по умолчанию 6): ").strip()
    max_len = int(max_len_str) if max_len_str.isdigit() else 6

    processes = mp.cpu_count()
    print(f"[MrLaURa] Использую {processes} ядер CPU.")

    bf = HumanBruteforce(target=target_input, target_type=target_type,
                         word1=w1, word2=w2, word3=w3,
                         max_len=max_len, processes=processes)
    found = bf.run()
    if found:
        print(f"\n[MrLaURa] ПАРОЛЬ НАЙДЕН: {found}")
    else:
        print("\n[MrLaURa] ПАРОЛЬ НЕ НАЙДЕН (попробуйте увеличить max_len или изменить слова)")

if __name__ == '__main__':
    mp.freeze_support()
    main()