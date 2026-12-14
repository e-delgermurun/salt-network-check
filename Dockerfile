FROM python:3.10-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      openssh-client iputils-ping && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "salt==3006.*" napalm
RUN pip install --no-cache-dir "ansible-core==2.17.*" paramiko && \
    ansible-galaxy collection install "cisco.ios:>=9.0.0,<10.0.0" ansible.netcommon \
      -p /usr/share/ansible/collections
CMD ["sleep", "infinity"]
