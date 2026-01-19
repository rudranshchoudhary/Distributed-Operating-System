import sys
import os

# Add the server/protos directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'protos'))


sys.path.append(os.path.dirname(os.path.dirname(__file__)))


import grpc
from concurrent import futures
from protos import lms_pb2
from protos import lms_pb2_grpc

from llm.model import generate_answer  # Simulate LLM response

class TutoringService(lms_pb2_grpc.TutoringServicer):
    def getLLMAnswerResponse(self, request, context):
        # Simulate LLM processing
        answer = generate_answer(request.query, request.context)
        return lms_pb2.LLMResponse(status="success", answer=answer)

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=5))
    lms_pb2_grpc.add_TutoringServicer_to_server(TutoringService(), server)
    server.add_insecure_port('[::]:50052')
    server.start()
    print("Tutoring Server started on port 50052.")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
