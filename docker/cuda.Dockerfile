FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl cmake g++ git libssl-dev nlohmann-json3-dev python3 && \
    curl -fsSL https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/cuda-keyring_1.1-1_all.deb -o /tmp/cuda-keyring.deb && \
    dpkg -i /tmp/cuda-keyring.deb && apt-get update && \
    apt-get install -y --no-install-recommends cuda-nvcc-13-5=13.5.79-1 cuda-cudart-dev-13-5 && \
    rm /tmp/cuda-keyring.deb && apt-get clean
ENV PATH="/usr/local/cuda-13.5/bin:${PATH}"
WORKDIR /work
