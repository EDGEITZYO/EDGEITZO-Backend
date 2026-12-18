import os

# 테스트에서 TestClient가 앱을 띄울 때 BGE 모델(2GB)을 올리는 예열이 돌지 않게 한다.
os.environ.setdefault("WARMUP_ENABLED", "false")
