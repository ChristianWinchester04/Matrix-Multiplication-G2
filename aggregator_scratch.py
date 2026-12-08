# old aggregator related code from server.py
# i moved it out because i lowk forgot we needed a separate agg container
# but some of this stuff will be useful to you christian
import socket
import struct
import numpy as np
import time

NUM_CLIENTS = 3
shouldIDoACorrectnessCheckOrNah = True



def recv_exact(sock, n):
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("client disconnected")
        data += chunk
    return data


def recv_matrix(sock):
    rows, cols = struct.unpack("!II", recv_exact(sock, 8))
    return np.frombuffer(recv_exact(sock, rows * cols * 8), dtype="<f8").reshape(rows, cols)


agg = socket.socket()
agg.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # Something to prevent issues when restarting
agg.bind(("0.0.0.0", 5001))
agg.listen()

results = [None] * NUM_CLIENTS
for _ in range(NUM_CLIENTS):
    conn = agg.accept()[0]
    _, job_id = struct.unpack("!BI", recv_exact(conn, 5))  # RESULT header: type + job id
    results[job_id] = recv_matrix(conn)  # results arrive in any order, job id says where each strip of matrix goes
    conn.close()

final_matrix = np.vstack(results) # separated the print from the time measurement. not sure how much of a difference it makes.
end_time = time.time()
print(f"End Time: {end_time}", flush=True)
print(final_matrix, flush=True)

if shouldIDoACorrectnessCheckOrNah:
    del results  # final matrix should already hold it so its safe to clear this
    np.random.seed(1)  # same seed as server.py's
    n = final_matrix.shape[0]
    A = np.random.randint(1, 10, (n, n)).astype("<f8")
    B = np.random.randint(1, 10, (n, n)).astype("<f8")
    print("B4B match with single-process A  B:", np.array_equal(final_matrix, A @ B), flush=True)

time.sleep(15) # Keeps the container open long enough to see the data in docker