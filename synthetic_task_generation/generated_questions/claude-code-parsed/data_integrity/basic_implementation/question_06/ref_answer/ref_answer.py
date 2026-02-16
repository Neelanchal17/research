#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: Multi-Version Integrity

Answer Derivation:
    This question tests understanding of multi-version integrity tracking.
    Key aspects:
    1. Version tracking with timestamps
    2. Corruption timeline identification
    3. Efficient version storage
    4. Recovery from last good version
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """
## Multi-Version Integrity Design

### 1. Version Tracking

```python
class MultiVersionIntegrity:
    def __init__(self, max_versions=10):
        self.version_store = {}  # block_id -> list of versions
        self.max_versions = max_versions

    def record_version(self, block_id, data, timestamp=None):
        '''Record new version with integrity metadata'''
        ts = timestamp or time.time()
        checksum = compute_checksum(data)

        if block_id not in self.version_store:
            self.version_store[block_id] = []

        version_info = {
            "version": len(self.version_store[block_id]),
            "timestamp": ts,
            "checksum": checksum,
            "data_hash": sha256(data).hexdigest()[:16]
        }

        self.version_store[block_id].append(version_info)

        # Trim old versions
        if len(self.version_store[block_id]) > self.max_versions:
            self.version_store[block_id].pop(0)

        return version_info
```

### 2. Corruption Timeline Identification

```python
def find_corruption_point(self, block_id, current_data):
    '''Identify when corruption occurred'''
    current_checksum = compute_checksum(current_data)
    versions = self.version_store.get(block_id, [])

    # Check if current matches any historical version
    for v in reversed(versions):
        if v["checksum"] == current_checksum:
            # Current data matches this old version
            # Corruption must have occurred after this point
            return {
                "corrupted_since": v["timestamp"],
                "matches_version": v["version"],
                "status": "reverted_to_old"
            }

    # Current doesn't match any version - new corruption
    if versions:
        return {
            "corrupted_since": versions[-1]["timestamp"],
            "last_good_version": versions[-1]["version"],
            "last_good_checksum": versions[-1]["checksum"],
            "recoverable": True
        }

    return {"corrupted_since": "unknown", "recoverable": False}
```

### 3. Storage Efficiency

```python
class EfficientVersionStore:
    def __init__(self, max_versions=10):
        self.max_versions = max_versions
        self.dedup_hashes = {}  # hash -> data location

    def store_version(self, block_id, data):
        '''Store with deduplication'''
        data_hash = sha256(data).hexdigest()

        # Only store unique data
        if data_hash not in self.dedup_hashes:
            self.dedup_hashes[data_hash] = self._store_data(data)

        # Version metadata is lightweight
        return {
            "checksum": compute_checksum(data),
            "data_ref": data_hash,  # Reference to deduplicated data
            "timestamp": time.time()
        }
```

Storage overhead:
- ~64 bytes metadata per version
- Deduplicated data storage
- Automatic trimming of old versions

### 4. Recovery Capability

```python
def rollback_to_good(self, block_id, current_data):
    '''Rollback to last known good version'''
    corruption_info = self.find_corruption_point(block_id, current_data)

    if corruption_info.get("recoverable"):
        good_version = corruption_info["last_good_version"]
        good_data = self.get_version_data(block_id, good_version)
        return {
            "action": "rollback",
            "from_version": "corrupted",
            "to_version": good_version,
            "data": good_data
        }
    else:
        return {"action": "none", "reason": "No good version available"}

def get_last_good_checksum(self, block_id):
    '''Get checksum of most recent good version'''
    versions = self.version_store.get(block_id, [])
    return versions[-1]["checksum"] if versions else None
```
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
