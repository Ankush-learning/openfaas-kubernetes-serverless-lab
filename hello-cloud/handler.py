def handle(event, context):
    return {
        "message": "Hello from Serverless Computing!",
        "platform": "OpenFaaS",
        "orchestration": "Kubernetes",
        "function": "hello-cloud",
    }
