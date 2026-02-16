# Hard Disk Drives

Hard disk drives use spinning platters and moving read/write heads, making access time heavily dependent on head positioning. This topic covers disk I/O scheduling algorithms that optimize request ordering to minimize seek distances and rotational latency. Students implement schedulers like FCFS (First-Come-First-Served) and SSTF (Shortest Seek Time First), learn to use Linux kernel data structures like list_head for request queues, and debug issues such as request starvation where certain I/O requests may be indefinitely delayed.
