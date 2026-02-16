#!/usr/bin/env python3
"""
Reference answer for: NFS Trace Analysis Question 5: Client Traffic Matrix Answer Derivation: Building a traffic matrix by: 1. Identifying the server address (consistent destination for requests) 2. Extracting unique client addresses 3. Counting requests per client 4. Analyzing traffic distribution balance The trace typically shows one server (30.0801) with multiple clients.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Analyzing the traffic matrix from the trace: Server Identification:
- The server address is 30.0801 (appears as destination for requests 'C' and source for replies 'R') Client Identification and Traffic Distribution:
- Client 31.0320: Handles GETATTR requests (moderate traffic)
- Client 32.03fe: High volume of READ/WRITE operations
- Client 32.03fa: High volume of READ operations
- Client 32.03ff: High volume of WRITE operations
- Client 33.03fe: Some READ operations
- Client 33.03fd: Some READ operations
- Client 33.03fc: Some READ operations Traffic Distribution Analysis:
- The clients in the 32.03xx range dominate the traffic
- A few clients (32.03fe, 32.03fa, 32.03ff) generate the majority of requests
- Client 31.0320 primarily does metadata operations (GETATTR)
- Clients 33.03xx contribute less traffic Conclusion:
The traffic is NOT evenly balanced. A small number of clients (primarily in the 32.03xx range) dominate the workload, which is typical in many real-world NFS deployments where a few active workstations or application servers generate most of the I/O load."""


if __name__ == "__main__":
    print(get_reference_answer())
