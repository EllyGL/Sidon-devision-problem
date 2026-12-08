#!/bin/bash
set -eu
root=$(pwd);export PATH=/root/miniconda3/bin:$PATH
id=/root/.ssh/sidon82-github-progress
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$root/github-known-hosts -i $id -o Hostname=ssh.github.com -p 443"
if ! timeout 22 git ls-remote git@github.com:EllyGL/Sidon-devision-problem.git HEAD >cloud-git-test.log 2>&1; then
  export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$root/github-known-hosts -i $id"
  timeout 22 git ls-remote git@github.com:EllyGL/Sidon-devision-problem.git HEAD >>cloud-git-test.log 2>&1 || { cat cloud-git-test.log; exit 2; }
fi
if test -s cloud-reporter.pid && kill -0 "$(cat cloud-reporter.pid)" 2>/dev/null; then echo 'already running'; exit 0; fi
nohup python3 cloud_reporter.py --root "$root" --checkout "$root/github-progress-checkout" --interval 900 >cloud-reporter.log 2>&1 < /dev/null &
echo $! >cloud-reporter.pid; cat cloud-reporter.pid
