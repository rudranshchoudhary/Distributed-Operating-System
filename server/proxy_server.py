import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'protos'))

import grpc
from concurrent import futures
from protos import lms_pb2
from protos import lms_pb2_grpc

class ProxyLMSService(lms_pb2_grpc.LMSServicer):
    def __init__(self):
        # Set the initial leader address (this can be any Raft node you expect to start as leader)
        self.current_leader_address = "localhost:50054"  # Assuming Raft Node 1 starts as leader

    def forward_to_leader(self, request, method_name):
        try:
            # Connect to the current leader
            with grpc.insecure_channel(self.current_leader_address) as channel:
                stub = lms_pb2_grpc.LMSStub(channel)
                method = getattr(stub, method_name)
                return method(request)
        except grpc.RpcError:
            # If the leader is down, try to find the new leader
            self.try_next_leader()
            # Retry forwarding the request with the new leader address
            return self.forward_to_leader(request, method_name)

    def try_next_leader(self):
        # Iterate through known Raft nodes to find the new leader
        for address in ["localhost:50052", "localhost:50053"]:
            try:
                with grpc.insecure_channel(address) as channel:
                    stub = lms_pb2_grpc.LMSStub(channel)
                    # Perform a simple RPC call to check if the node is responsive
                    response = stub.login(lms_pb2.LoginRequest(username="dummy", password="dummy"))
                    if response.status in ["success", "failure"]:
                        # Update the proxy to the new leader address
                        self.current_leader_address = address
                        print(f"New leader detected at {address}. Proxy updated.")
                        return
            except grpc.RpcError:
                continue

        print("Failed to find a new leader. The system may be down.")

    # Forward the login request to the actual leader
    def login(self, request, context):
        return self.forward_to_leader(request, "login")

    # You should implement similar forwarding for other methods:
    def register(self, request, context):
        return self.forward_to_leader(request, "register")

    def get(self, request, context):
        return self.forward_to_leader(request, "get")

    def post(self, request, context):
        return self.forward_to_leader(request, "post")

    def gradeStudent(self, request, context):
        return self.forward_to_leader(request, "gradeStudent")

    def giveFeedback(self, request, context):
        return self.forward_to_leader(request, "giveFeedback")

def serve_proxy():
    # Create a gRPC server
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    lms_pb2_grpc.add_LMSServicer_to_server(ProxyLMSService(), server)
    server.add_insecure_port('[::]:50051')  # Listen on port 50051 for client requests
    server.start()
    print("Proxy server started on port 50051.")
    server.wait_for_termination()

if __name__ == "__main__":
    serve_proxy()
