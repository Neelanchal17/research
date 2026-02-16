# Flash SSD

Flash SSDs require specialized software layers to manage the unique characteristics of NAND flash memory, which can only be written once before requiring an expensive erase operation. This topic covers Flash Translation Layer (FTL) design including logical-to-physical page mapping, garbage collection for reclaiming invalid pages, and wear leveling to extend device lifespan. Students implement mapping tables, block state tracking, and learn techniques for maintaining mapping consistency across power failures through journaling and checkpoint mechanisms.
