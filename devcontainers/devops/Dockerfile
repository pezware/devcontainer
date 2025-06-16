# DevOps Development Container
# Based on Ubuntu 24.04 with comprehensive DevOps tooling

FROM ubuntu:24.04

# Prevent interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

# Set up user and directories
ARG USERNAME=devuser
ARG USER_UID=1000
ARG USER_GID=1000

# Install base packages
RUN apt-get update && apt-get install -y \
    # Base system tools
    curl \
    wget \
    git \
    unzip \
    zip \
    jq \
    yq \
    tree \
    htop \
    btop \
    nano \
    vim \
    # Build tools
    build-essential \
    software-properties-common \
    apt-transport-https \
    ca-certificates \
    gnupg \
    lsb-release \
    # Python and development
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    # Network tools
    net-tools \
    dnsutils \
    iputils-ping \
    telnet \
    # Security tools
    openssh-client \
    gpg \
    # Terminal tools
    tmux \
    screen \
    # Modern CLI tools
    ripgrep \
    fd-find \
    bat \
    eza \
    # Process tools
    psmisc \
    procps \
    && rm -rf /var/lib/apt/lists/*

# Create user (handle existing GID/UID conflicts)
RUN set -e; \
    # Check if UID 1000 exists and get available UID
    if id -u 1000 > /dev/null 2>&1; then \
        ACTUAL_UID=$(awk -F: 'BEGIN{uid=1001} {if($3>=uid && $3<60000) uid=$3+1} END{print uid}' /etc/passwd); \
    else \
        ACTUAL_UID=$USER_UID; \
    fi; \
    # Create group if it doesn't exist
    if ! getent group $USER_GID > /dev/null 2>&1; then \
        groupadd --gid $USER_GID $USERNAME; \
    fi; \
    # Create user with available UID
    if ! id -u $USERNAME > /dev/null 2>&1; then \
        useradd --uid $ACTUAL_UID --gid $USER_GID -m $USERNAME; \
        echo "$USERNAME:$USERNAME" | chpasswd; \
    fi; \
    usermod -aG sudo $USERNAME || true; \
    echo "$USERNAME ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

# Install modern tools
RUN curl -fsSL https://github.com/junegunn/fzf/releases/download/0.44.1/fzf-0.44.1-linux_amd64.tar.gz | tar -xz -C /usr/local/bin

# Install Docker CLI and Docker Compose
RUN curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null \
    && apt-get update \
    && apt-get install -y docker-ce-cli docker-compose-plugin \
    && rm -rf /var/lib/apt/lists/*

# Install kubectl
RUN curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/$(dpkg --print-architecture)/kubectl" \
    && install kubectl /usr/local/bin/kubectl \
    && rm kubectl

# Install Helm
RUN curl https://baltocdn.com/helm/signing.asc | gpg --dearmor | tee /usr/share/keyrings/helm.gpg > /dev/null \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/helm.gpg] https://baltocdn.com/helm/stable/debian/ all main" | tee /etc/apt/sources.list.d/helm-stable-debian.list \
    && apt-get update \
    && apt-get install -y helm \
    && rm -rf /var/lib/apt/lists/*

# Install Terraform
RUN wget -O- https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | tee /etc/apt/sources.list.d/hashicorp.list \
    && apt-get update \
    && apt-get install -y terraform \
    && rm -rf /var/lib/apt/lists/*

# Install AWS CLI v2
RUN ARCH=$(dpkg --print-architecture) \
    && if [ "$ARCH" = "amd64" ]; then AWS_ARCH="x86_64"; else AWS_ARCH="aarch64"; fi \
    && curl "https://awscli.amazonaws.com/awscli-exe-linux-${AWS_ARCH}.zip" -o "awscliv2.zip" \
    && unzip awscliv2.zip \
    && ./aws/install \
    && rm -rf aws awscliv2.zip

# Install Azure CLI
RUN curl -sL https://aka.ms/InstallAzureCLIDeb | bash

# Install Google Cloud CLI
RUN echo "deb [signed-by=/usr/share/keyrings/cloud.google.gpg] https://packages.cloud.google.com/apt cloud-sdk main" | tee -a /etc/apt/sources.list.d/google-cloud-sdk.list \
    && curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | gpg --dearmor -o /usr/share/keyrings/cloud.google.gpg \
    && apt-get update \
    && apt-get install -y google-cloud-cli \
    && rm -rf /var/lib/apt/lists/*

# Install GitHub CLI
RUN curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg \
    && chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null \
    && apt-get update \
    && apt-get install -y gh \
    && rm -rf /var/lib/apt/lists/*

# Install Neovim from apt (stable version)
RUN apt-get update && apt-get install -y neovim && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package manager)
USER $USERNAME
WORKDIR /home/$USERNAME

RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Set up basic shell aliases and configuration
RUN echo 'alias ll="ls -la"' >> /home/$USERNAME/.bashrc \
    && echo 'alias k="kubectl"' >> /home/$USERNAME/.bashrc \
    && echo 'alias tf="terraform"' >> /home/$USERNAME/.bashrc \
    && echo 'alias dc="docker-compose"' >> /home/$USERNAME/.bashrc \
    && echo 'export PATH="/home/$USERNAME/.local/bin:$PATH"' >> /home/$USERNAME/.bashrc

# Create common directories
RUN mkdir -p \
    /home/$USERNAME/.config \
    /home/$USERNAME/.local/bin \
    /home/$USERNAME/.terraform.d \
    /home/$USERNAME/.kube \
    /home/$USERNAME/.aws \
    /home/$USERNAME/workspace \
    /home/$USERNAME/.venvs

# Copy configuration files
COPY configs/ /home/$USERNAME/.config/
COPY scripts/setup-configs.sh /tmp/setup-configs.sh

# Run configuration setup (as root)
USER root
RUN chmod +x /tmp/setup-configs.sh && USERNAME=$USERNAME /tmp/setup-configs.sh
USER $USERNAME

# Set up Python environment
RUN /home/$USERNAME/.local/bin/uv venv /home/$USERNAME/.venvs/default \
    && /home/$USERNAME/.local/bin/uv pip install \
        --python /home/$USERNAME/.venvs/default/bin/python \
        requests \
        rich \
        click \
        pyyaml \
        jinja2 \
        boto3 \
        kubernetes \
        terraform-compliance

# Set default shell to bash (already default)
USER root

# Add local bin to PATH
ENV PATH="/home/$USERNAME/.local/bin:$PATH"

# Set working directory
USER $USERNAME
WORKDIR /home/$USERNAME/workspace

# Default command
CMD ["/bin/bash"]