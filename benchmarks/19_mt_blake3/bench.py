import os
import struct
from concurrent.futures import ThreadPoolExecutor

IV0 = 0x6A09E667
IV1 = 0xBB67AE85
IV2 = 0x3C6EF372
IV3 = 0xA54FF53A
IV4 = 0x510E527F
IV5 = 0x9B05688C
IV6 = 0x1F83D9AB
IV7 = 0x5BE0CD19

THREADS = 16
CHUNK_BYTES = 4 * 1024 * 1024
NUM_TASKS = 64


def blake3_compress_cv(
    s0: int, s1: int, s2: int, s3: int, s4: int, s5: int, s6: int, s7: int,
    m0: int, m1: int, m2: int, m3: int, m4: int, m5: int, m6: int, m7: int,
    m8: int, m9: int, m10: int, m11: int, m12: int, m13: int, m14: int, m15: int,
    ctr_lo: int, ctr_hi: int, block_len: int, flags: int,
) -> tuple[int, int, int, int, int, int, int, int]:
    M = 0xFFFFFFFF
    s8 = 0x6A09E667
    s9 = 0xBB67AE85
    s10 = 0x3C6EF372
    s11 = 0xA54FF53A
    s12 = ctr_lo
    s13 = ctr_hi
    s14 = block_len
    s15 = flags

    # Round 0
    s0 = (s0 + s4 + m0) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m1) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m2) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m3) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m4) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m5) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m6) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m7) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m8) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m9) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m10) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m11) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m12) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m13) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m14) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m15) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 1
    s0 = (s0 + s4 + m2) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m6) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m3) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m10) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m7) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m0) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m4) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m13) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m1) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m11) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m12) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m5) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m9) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m14) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m15) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m8) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 2
    s0 = (s0 + s4 + m3) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m4) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m10) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m12) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m13) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m2) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m7) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m14) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m6) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m5) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m9) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m0) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m11) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m15) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m8) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m1) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 3
    s0 = (s0 + s4 + m10) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m7) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m12) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m9) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m14) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m3) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m13) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m15) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m4) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m0) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m11) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m2) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m5) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m8) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m1) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m6) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 4
    s0 = (s0 + s4 + m12) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m13) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m9) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m11) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m15) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m10) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m14) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m8) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m7) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m2) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m5) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m3) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m0) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m1) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m6) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m4) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 5
    s0 = (s0 + s4 + m9) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m14) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m11) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m5) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m8) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m12) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m15) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m1) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m13) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m3) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m0) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m10) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m2) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m6) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m4) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m7) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    # Round 6
    s0 = (s0 + s4 + m11) & M; x = s12 ^ s0; s12 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s4 + m15) & M; x = s12 ^ s0; s12 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s12) & M; x = s4 ^ s8; s4 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s5 + m5) & M; x = s13 ^ s1; s13 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s5 + m0) & M; x = s13 ^ s1; s13 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s13) & M; x = s5 ^ s9; s5 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s6 + m1) & M; x = s14 ^ s2; s14 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s6 + m9) & M; x = s14 ^ s2; s14 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s14) & M; x = s6 ^ s10; s6 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s7 + m8) & M; x = s15 ^ s3; s15 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s7 + m6) & M; x = s15 ^ s3; s15 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s15) & M; x = s7 ^ s11; s7 = ((x >> 7) | (x << 25)) & M
    s0 = (s0 + s5 + m14) & M; x = s15 ^ s0; s15 = ((x >> 16) | (x << 16)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 12) | (x << 20)) & M
    s0 = (s0 + s5 + m10) & M; x = s15 ^ s0; s15 = ((x >> 8) | (x << 24)) & M; s10 = (s10 + s15) & M; x = s5 ^ s10; s5 = ((x >> 7) | (x << 25)) & M
    s1 = (s1 + s6 + m2) & M; x = s12 ^ s1; s12 = ((x >> 16) | (x << 16)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 12) | (x << 20)) & M
    s1 = (s1 + s6 + m12) & M; x = s12 ^ s1; s12 = ((x >> 8) | (x << 24)) & M; s11 = (s11 + s12) & M; x = s6 ^ s11; s6 = ((x >> 7) | (x << 25)) & M
    s2 = (s2 + s7 + m3) & M; x = s13 ^ s2; s13 = ((x >> 16) | (x << 16)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 12) | (x << 20)) & M
    s2 = (s2 + s7 + m4) & M; x = s13 ^ s2; s13 = ((x >> 8) | (x << 24)) & M; s8 = (s8 + s13) & M; x = s7 ^ s8; s7 = ((x >> 7) | (x << 25)) & M
    s3 = (s3 + s4 + m7) & M; x = s14 ^ s3; s14 = ((x >> 16) | (x << 16)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 12) | (x << 20)) & M
    s3 = (s3 + s4 + m13) & M; x = s14 ^ s3; s14 = ((x >> 8) | (x << 24)) & M; s9 = (s9 + s14) & M; x = s4 ^ s9; s4 = ((x >> 7) | (x << 25)) & M

    return s0 ^ s8, s1 ^ s9, s2 ^ s10, s3 ^ s11, s4 ^ s12, s5 ^ s13, s6 ^ s14, s7 ^ s15


def worker(tid: int, buf: bytes) -> list[tuple[int, bytes]]:
    unpack16 = struct.Struct("<16I").unpack_from
    pack8 = struct.Struct("<8I").pack
    compress = blake3_compress_cv
    results = []

    for task_id in range(tid, NUM_TASKS, THREADS):
        cv_stack: list[tuple[int, int, int, int, int, int, int, int]] = []
        push = cv_stack.append
        pop = cv_stack.pop
        local_chunks = 0
        base_counter = task_id * 4096

        for off in range(0, CHUNK_BYTES, 1024):
            ctr = base_counter + local_chunks
            ctr_lo = ctr & 0xFFFFFFFF
            ctr_hi = ctr >> 32
            c0 = IV0; c1 = IV1; c2 = IV2; c3 = IV3
            c4 = IV4; c5 = IV5; c6 = IV6; c7 = IV7

            m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15 = unpack16(buf, off)
            c0, c1, c2, c3, c4, c5, c6, c7 = compress(
                c0, c1, c2, c3, c4, c5, c6, c7,
                m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15,
                ctr_lo, ctr_hi, 64, 1,
            )
            for boff in range(off + 64, off + 960, 64):
                m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15 = unpack16(buf, boff)
                c0, c1, c2, c3, c4, c5, c6, c7 = compress(
                    c0, c1, c2, c3, c4, c5, c6, c7,
                    m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15,
                    ctr_lo, ctr_hi, 64, 0,
                )
            m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15 = unpack16(buf, off + 960)
            c0, c1, c2, c3, c4, c5, c6, c7 = compress(
                c0, c1, c2, c3, c4, c5, c6, c7,
                m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13, m14, m15,
                ctr_lo, ctr_hi, 64, 2,
            )

            local_chunks += 1
            total_chunks = local_chunks
            while (total_chunks & 1) == 0:
                l0, l1, l2, l3, l4, l5, l6, l7 = pop()
                fl = 12 if (total_chunks == 4096 and not cv_stack) else 4
                c0, c1, c2, c3, c4, c5, c6, c7 = compress(
                    IV0, IV1, IV2, IV3, IV4, IV5, IV6, IV7,
                    l0, l1, l2, l3, l4, l5, l6, l7,
                    c0, c1, c2, c3, c4, c5, c6, c7,
                    0, 0, 64, fl,
                )
                total_chunks >>= 1
            push((c0, c1, c2, c3, c4, c5, c6, c7))

        results.append((task_id, pack8(*cv_stack[0])))

    return results


def _read_exact(fd: int, n: int) -> bytes:
    chunks = []
    rem = n
    while rem > 0:
        data = os.read(fd, rem)
        if not data:
            break
        chunks.append(data)
        rem -= len(data)
    return b"".join(chunks)


def main() -> None:
    buf = bytes(((i * 31 + 17) ^ (i >> 7)) & 0xFF for i in range(CHUNK_BYTES))
    digests = bytearray(NUM_TASKS * 32)
    tasks_per = NUM_TASKS // THREADS
    payload_size = tasks_per * 36  # <I + 32B = 36 bytes (4 * 36 = 144 bytes)

    if hasattr(os, "fork"):
        pipes = []
        for t in range(THREADS):
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                for pr, _ in pipes:
                    os.close(pr)
                res = worker(t, buf)
                out = bytearray()
                for task_id, dig in res:
                    out.extend(struct.pack("<I", task_id))
                    out.extend(dig)
                os.write(wfd, out)
                os.close(wfd)
                os._exit(0)
            os.close(wfd)
            pipes.append((rfd, pid))

        for rfd, pid in pipes:
            raw = _read_exact(rfd, payload_size)
            os.close(rfd)
            os.waitpid(pid, 0)
            for off in range(0, payload_size, 36):
                task_id = struct.unpack_from("<I", raw, off)[0]
                digests[task_id * 32:task_id * 32 + 32] = raw[off + 4:off + 36]
    else:
        with ThreadPoolExecutor(max_workers=THREADS) as ex:
            futs = [ex.submit(worker, t, buf) for t in range(THREADS)]
            for f in futs:
                for task_id, dig in f.result():
                    digests[task_id * 32:task_id * 32 + 32] = dig

    xor_d = bytearray(32)
    fnv = 14695981039346656037
    prime = 1099511628211
    mask64 = 0xFFFFFFFFFFFFFFFF
    for t in range(NUM_TASKS):
        base = t * 32
        for k in range(32):
            b = digests[base + k]
            xor_d[k] ^= b
            fnv = ((fnv ^ b) * prime) & mask64

    print(f"RESULT={xor_d.hex()}:{fnv}")


if __name__ == "__main__":
    main()
