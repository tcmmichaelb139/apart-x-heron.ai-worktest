import docker
import tempfile
import os
import re
from logger import setup_logging

logger = setup_logging("sandbox")

DOCKERFILE_CONTENT = """
FROM python:3.12-slim
RUN pip install pytest
WORKDIR /app
"""


class DockerSandbox:
    """Executes code and tests in an isolated Docker container."""

    def __init__(self):
        self.client = docker.from_env()
        self.image_name = "agent-sandbox:latest"
        self._ensure_image()

    def _ensure_image(self):
        try:
            self.client.images.get(self.image_name)
            logger.debug("Sandbox image already exists")
        except docker.errors.ImageNotFound:
            logger.info("Building sandbox Docker image...")
            with tempfile.TemporaryDirectory() as tmpdir:
                dockerfile_path = os.path.join(tmpdir, "Dockerfile")
                with open(dockerfile_path, "w") as f:
                    f.write(DOCKERFILE_CONTENT)
                self.client.images.build(path=tmpdir, tag=self.image_name, rm=True)
            logger.info("Sandbox image built successfully")

    def run_tests(self, code: str, tests: str, timeout: int = 30) -> dict:
        with tempfile.TemporaryDirectory() as tmpdir:
            code_path = os.path.join(tmpdir, "solution.py")
            with open(code_path, "w") as f:
                f.write(code)

            test_content = f"from solution import *\n\n{tests}"
            test_path = os.path.join(tmpdir, "test_solution.py")
            with open(test_path, "w") as f:
                f.write(test_content)

            try:
                container = self.client.containers.run(
                    self.image_name,
                    command="pytest test_solution.py -v --tb=short",
                    volumes={tmpdir: {"bind": "/app", "mode": "rw"}},
                    working_dir="/app",
                    detach=True,
                    stderr=True,
                    stdout=True,
                )

                result = container.wait(timeout=timeout)
                output = container.logs().decode("utf-8")
                container.remove()

                passed = result["StatusCode"] == 0
                logger.debug(f"Test output:\n{output}")
                return {"passed": passed, "output": output, "error": ""}

            except docker.errors.ContainerError as e:
                output = e.stderr.decode("utf-8") if e.stderr else str(e)
                logger.debug(f"Test failed:\n{output}")
                return {"passed": False, "output": output, "error": ""}

            except Exception as e:
                logger.error(f"Container error: {e}")
                return {"passed": False, "output": "", "error": str(e)}


def extract_code_blocks(response: str) -> tuple[str, str]:
    """Extract code and test blocks from agent response."""
    pattern = r"```python\s*(.*?)```"
    blocks = re.findall(pattern, response, re.DOTALL)

    code_block = ""
    test_block = ""

    for block in blocks:
        block = block.strip()
        if "def test_" in block or "import pytest" in block:
            test_block = block
        elif "def " in block:
            code_block = block

    return code_block, test_block
