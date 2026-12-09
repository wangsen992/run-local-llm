import os
import subprocess
from pathlib import Path
import logging
import argparse

from llm_local.pi_agent_base import PiAgentBase

logger = logging.getLogger(__name__)

def build_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", help="hostname")
    parser.add_argument("--port", help="port")
    parser.add_argument("--agent-dir", help="agent_dir") 
    parser.add_argument("--clone", help="clone") 
    parser.add_argument("--overwrite", help="overwrite", type=bool,
                        default=False) 
    parser.add_argument("--model", help="model")
    args = parser.parse_args()
    return args

class PiTuiAgent(PiAgentBase):

    def run_tui(self,args):
        envs = os.environ.copy()
        envs["PI_CODING_AGENT_DIR"] = self.pi_coding_agent_dir.as_posix()
        cmd = ["pi"]
        if args.model:
            cmd.extend(["--model", args.model])
        result = subprocess.run(cmd, cwd=self.workspace_dir, env=envs)

if __name__ == "__main__":

    args = build_args()
    pi = PiTuiAgent(
            agent_dir=args.agent_dir,
            hostname=args.host,
            port=args.port,
            clone=args.clone,
            overwrite=args.overwrite)
    pi.run_tui(args=args)
