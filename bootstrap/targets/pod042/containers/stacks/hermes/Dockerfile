# syntax=docker/dockerfile:1
FROM nousresearch/hermes-agent:latest

ADD --chmod=u=rwX,go=rX https://github.com/NousResearch/hermes-official-plugins.git#main:claude-subscription-directsdk /opt/hermes/plugins/model-providers/claude-subscription-directsdk

RUN curl -fsSL https://claude.ai/install.sh | HOME=/tmp/claude bash \
    && install -m 0755 /tmp/claude/.local/bin/claude /usr/local/bin/claude \
    && rm -rf /tmp/claude
