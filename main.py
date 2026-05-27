import os
import json
import hashlib
import random
import signal
import multiprocessing as mp
import ecdsa

# ==============================
# 설정 (퍼즐 조건 반영)
# ==============================
START_KEY = int("400000000000000000", 16)
END_KEY   = int("7fffffffffffffffff", 16)

TARGET_ADDRESS = "1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU"

RESULT_FILE = "result.json"

NUM_PROCESSES = round(mp.cpu_count() / 2)

# Bloom Filter 설정
BLOOM_SIZE = 10_000_000  # 비트 수
HASH_COUNT = 3

# ==============================
# Base58
# ==============================
ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

def base58_encode(b):
    num = int.from_bytes(b, 'big')
    encode = ''
    while num > 0:
        num, rem = divmod(num, 58)
        encode = ALPHABET[rem] + encode

    for byte in b:
        if byte == 0:
            encode = '1' + encode
        else:
            break
    return encode


# ==============================
# private key → compressed address
# ==============================
def private_to_address(private_key_int):
    private_key_bytes = private_key_int.to_bytes(32, 'big')

    sk = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)
    vk = sk.verifying_key

    x = vk.to_string()[:32]
    y = vk.to_string()[32:]

    # compressed public key
    if int.from_bytes(y, 'big') % 2 == 0:
        public_key = b'\x02' + x
    else:
        public_key = b'\x03' + x

    sha256 = hashlib.sha256(public_key).digest()
    ripemd160 = hashlib.new('ripemd160', sha256).digest()

    versioned = b'\x00' + ripemd160
    checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]

    address_bytes = versioned + checksum
    return base58_encode(address_bytes)


# ==============================
# 결과 저장
# ==============================
def save_result(key, address, count):
    with open(RESULT_FILE, "w") as f:
        json.dump({
            "private_key": hex(key),
            "address": address,
            "attempts": count
        }, f)

# ==============================
# 워커
# ==============================
def worker(count, stop_event):
    while not stop_event.is_set():
        key = random.randint(START_KEY, END_KEY)

        address = private_to_address(key)

        with count.get_lock():
            count.value += 1
            c = count.value

        if c % 10000 == 0:
            print(f"[{c}] Trying key: {hex(key)}, address: {address}")

        if address == TARGET_ADDRESS:
            print("🎯 FOUND! CONGRATULATION!!!!!!!")
            print(f"Key: {hex(key)}")

            save_result(key, address, c)
            stop_event.set()
            return


# ==============================
# 메인
# ==============================
def main():
    manager = mp.Manager()

    count = mp.Value('L', 0)
    stop_event = mp.Event()

    processes = []

    for _ in range(NUM_PROCESSES):
        p = mp.Process(target=worker, args=(count, stop_event))
        p.start()
        processes.append(p)

    def handler(sig, frame):
        print("\n⛔ 종료 요청. 프로세스 정리 중...")
        stop_event.set()

    signal.signal(signal.SIGINT, handler)

    for p in processes:
        p.join()

    print(f"총 시도 횟수: {count.value}")

if __name__ == "__main__":
    main()