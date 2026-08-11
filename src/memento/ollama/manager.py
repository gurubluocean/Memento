import os
import signal
import subprocess
import time
from urllib.parse import urlparse

from ollama import Client

from memento.config import settings


class OllamaManager:
    def __init__(
        self,
        startup_timeout: float = 15.0,
        poll_interval: float = 0.25,
    ) -> None:
        self._host = settings.llm.host
        self._model = settings.llm.model

        self._startup_timeout = startup_timeout
        self._poll_interval = poll_interval

        self._client = Client(host=self._host)

        self._process: subprocess.Popen[bytes] | None = None
        self._started_by_memento = False

    def ensure_ready(self) -> None:
        """
        Ensure Ollama is running and the configured model is available.

        If Ollama is already running, Memento takes no ownership of it.

        If Memento starts Ollama, Memento owns that process and will stop it
        during shutdown().
        """
        if not self._is_server_available():
            self._start()

        self._ensure_model_available()

    def shutdown(self) -> None:
        """
        Stop Ollama only when Memento started it.

        Safe to call multiple times.
        """
        if not self._started_by_memento:
            return

        process = self._process

        self._process = None
        self._started_by_memento = False

        if process is None:
            return

        if process.poll() is not None:
            return

        try:
            if os.name == "posix":
                os.killpg(
                    process.pid,
                    signal.SIGTERM,
                )
            else:
                process.terminate()

            process.wait(timeout=5)

        except subprocess.TimeoutExpired:
            if process.poll() is None:
                if os.name == "posix":
                    os.killpg(
                        process.pid,
                        signal.SIGKILL,
                    )
                else:
                    process.kill()

                process.wait()

        except ProcessLookupError:
            pass

    def is_model_available(self) -> bool:
        try:
            response = self._client.list()
        except Exception:
            return False

        return self._model in {
            model.model
            for model in response.models
        }

    def _is_server_available(self) -> bool:
        try:
            self._client.list()
            return True
        except Exception:
            return False

    def _start(self) -> None:
        if self._process is not None:
            if self._process.poll() is None:
                return

            self._process = None

        environment = os.environ.copy()
        environment["OLLAMA_HOST"] = self._ollama_host()

        try:
            if os.name == "posix":
                self._process = subprocess.Popen(
                    ["ollama", "serve"],
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            else:
                self._process = subprocess.Popen(
                    ["ollama", "serve"],
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

        except OSError as exc:
            raise RuntimeError(
                "Failed to start Ollama. "
                "Make sure the 'ollama' command is installed "
                "and available on PATH."
            ) from exc

        self._started_by_memento = True

        try:
            self._wait_until_ready()
        except Exception:
            self.shutdown()
            raise

    def _wait_until_ready(self) -> None:
        deadline = time.monotonic() + self._startup_timeout

        while time.monotonic() < deadline:
            if self._is_server_available():
                return

            if self._process is not None:
                return_code = self._process.poll()

                if return_code is not None:
                    raise RuntimeError(
                        "Ollama exited before becoming ready "
                        f"(exit code: {return_code})."
                    )

            time.sleep(self._poll_interval)

        raise RuntimeError(
            "Timed out waiting for Ollama to become ready."
        )

    def _ensure_model_available(self) -> None:
        try:
            response = self._client.list()
        except Exception as exc:
            raise RuntimeError(
                "Ollama became unavailable after startup."
            ) from exc

        available = {
            model.model
            for model in response.models
        }

        if self._model not in available:
            raise RuntimeError(
                f'Model "{self._model}" is not available. '
                f"Run: ollama pull {self._model}"
            )

    def _ollama_host(self) -> str:
        parsed = urlparse(self._host)

        if not parsed.hostname or not parsed.port:
            raise RuntimeError(
                f"Invalid Ollama host configuration: {self._host}"
            )

        return f"{parsed.hostname}:{parsed.port}"

    @property
    def model(self) -> str:
        return self._model

    def warmup(self) -> None:
        """Ensure Ollama and the configured model are ready."""
        self.ensure_ready()
