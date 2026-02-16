# Data Integrity

Data integrity mechanisms detect and prevent silent data corruption caused by disk defects, cosmic rays, firmware bugs, or other hardware failures. This topic covers implementing checksum algorithms (such as CRC32, XOR, and Fletcher checksums) for block-level verification in the Linux kernel's dm-integrity target. Students learn to compute, store, and verify checksums during read/write operations, handle cross-architecture endianness issues, and understand how modern storage systems protect against undetected bit flips that could silently corrupt stored data.
