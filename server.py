import argparse
import socket
import struct
import time
import random
import numpy as np

# JOB    server -> client: type=1 (1B) + job id (4B) + A strip + all of B
# RESULT client -> server: type=2 (1B) + job id (4B) + C strip
# DONE   server -> client: type=3 (1B)

NUM_CLIENTS = 3   # must match client comtainers within compose
JOB, DONE = 1, 3  # my message types from client.py


#____________________________________________________________________________ the goat james' matrix code
# Matrix generation function
def generate_matrices(rows_A, cols_A, rows_B, cols_B):
    if cols_A != rows_B:
        raise ValueError("Number of columns in A must be equal to the number of rows in B.")
    # Generate random integer matrices A and B
    matrix_A = np.random.randint(1, 10, (rows_A, cols_A))
    matrix_B = np.random.randint(1, 10, (rows_B, cols_B))
    # Return matrix_A and matrix_B in a tuple of matrices
    return matrix_A, matrix_B

def divide_matrices(matrices_tuple, total_clients):

    # Needs to split the left matrix and update the 
    # tuple so no data is lost. Also needs to 
    # transpose the right matrix to rows for more
    # efficient stride(python uses row major order).
    # The entire right matrix should be sent to each client
    # to avoid high packet overhead. 

    # Put all of matrix A in one array, then
    # all of matrix B in another.
    A, B = matrices_tuple
    A_blocks = np.array_split(A, total_clients)
    return A_blocks, B

#________________________________________________________________________

def matrix_bytes(m):
    # rows col header then numbers (int64?)
    return struct.pack("!II", *m.shape) + m.astype("<i8").tobytes()

def create_packet(job_id, a_block, b):
    #type, job id, client strip of a, all of b
    return struct.pack("!BI", JOB, job_id) + matrix_bytes(a_block) + matrix_bytes(b)

# Clients are going to need to talk to eachother to send 
# data from the split matrices back to the other clients that 
# haven't multiplied the other ones together yet. 

# Add time and memory data to see if splitting the right matrix 
# saves on packet overhead. Maybe add telemetry for bandwidth data.

def recv_exact(sock, n):
    # read until we have exactly n bytes
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("client disconnected")
        data += chunk
    return data

def recv_matrix(sock):
    # read the rows/cols header, then exactly rows*cols*8 bytes of int64s
    rows, cols = struct.unpack("!II", recv_exact(sock, 8))
    return np.frombuffer(recv_exact(sock, rows * cols * 8), dtype="<i8").reshape(rows, cols)

def main():
    matrices = generate_matrices(5, 5, 5, 5) # Generates two random n * n matrices.
    A, B = matrices
    print("Matrix A:")
    print(A)
    print("Matrix B:")
    print(B)
    Ablocks, Bblock = divide_matrices(matrices, NUM_CLIENTS) # Splits the left matrix into blocks for each client.

    server = socket.socket()
    server.bind(("0.0.0.0", 5000))
    server.listen()
    clients = [server.accept()[0] for _ in range(NUM_CLIENTS)]

    for job_id, (conn, block) in enumerate(zip(clients, Ablocks)): #all clients get a friggin packet
        conn.sendall(create_packet(job_id, block, Bblock))

    results = []
    for conn in clients:
        recv_exact(conn, 5)  # skip RESULT header: type (1B) + job id (4B), results come back in send order
        results.append(recv_matrix(conn))
        conn.sendall(struct.pack("!B", DONE))  # client exits cleanly after this
        conn.close()

    C = np.vstack(results)
    print("Matrix C:")
    print(C)
    print("correct:", np.array_equal(C, A @ B), flush=True)


if __name__ == "__main__":
    main()