# connection_manager.py
import grpc
from protos import lms_pb2
from protos import lms_pb2_grpc
import time

# List of server addresses (replace with actual addresses of your Raft nodes)
raft_nodes = ["localhost:50051", "localhost:50052", "localhost:50053"]
current_leader = None

def connect_to_server():
    global current_leader

    # Try connecting to the known leader first
    if current_leader:
        try:
            channel = grpc.insecure_channel(current_leader)
            stub = lms_pb2_grpc.LMSStub(channel)
            # Check if the leader is reachable
            response = stub.ping(lms_pb2.PingRequest())
            if response.status == "OK":
                return stub
        except grpc.RpcError:
            print(f"Leader at {current_leader} is not reachable. Searching for a new leader...")

    # If the known leader is not available, iterate through other nodes
    for address in raft_nodes:
        if address == current_leader:
            continue  # Skip the current known leader, already checked
        try:
            channel = grpc.insecure_channel(address)
            stub = lms_pb2_grpc.LMSStub(channel)
            # Check if this node is the leader
            response = stub.ping(lms_pb2.PingRequest())
            if response.status == "OK" and response.is_leader:
                current_leader = address
                print(f"New leader found at {address}")
                return stub
        except grpc.RpcError:
            continue  # Try the next node

    raise Exception("Unable to connect to any server")

def send_request(request_function, *args, **kwargs):
    attempts = 3  # Number of retries
    while attempts > 0:
        try:
            stub = connect_to_server()
            return request_function(stub, *args, **kwargs)
        except Exception as e:
            print(f"Failed to send request: {e}")
            attempts -= 1
            time.sleep(2)  # Wait before retrying
    print("Unable to complete the request after multiple attempts.")
