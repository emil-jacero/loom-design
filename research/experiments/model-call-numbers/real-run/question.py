"""PROTOTYPE. A made-up flaw in a made-up program, long enough for the prompt cache."""
import json
facts=[f"Point {i}. In release {i}.{i%7} of the example program Lanternfish, the part that reads message number {i} checks its length after it has copied {i*16} bytes, so a peer on the local network that sends a longer message can stop the service, and the service starts again by itself after {i%9+1} seconds." for i in range(1,41)]
print(json.dumps({"id":"EXAMPLE-0001","title":"Lanternfish: a long message stops the service","text":" ".join(facts)}))
