# Crash Consistency

Crash consistency focuses on ensuring filesystem integrity after unexpected system failures such as power outages or kernel panics. This topic covers the Linux kernel's jbd2 journaling subsystem used by ext4, including transaction handle management, atomic commit protocols, and write ordering with flush barriers. Students learn to implement and debug mechanisms that guarantee either all changes from an operation are persisted or none are, preventing filesystem corruption and data loss when crashes occur mid-operation.
