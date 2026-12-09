"""app script to launch pi agent tui with podman as sandbox

`python -m llm_local.pi_tui_podman`

options:
    --host  hostname for inference server from host machine
    --port  port number for inference server from host machine
    --agent-dir     directory used for pi coding agent workspace
    --env           ENV=VAR for each environmental variables to pass
                    into podman

if agent-dir is not provided, a temporary agent dir will be created. If
agent-dir is provided, but does not exist, then it will also be created. If it
does exist, the agent-dir will be mapped and then checked when the pi_tui.py
script is called in the container for validity.
"""

import os
import argparse
from pathlib import Path
from llm_local.podman import Podman
import logging
from llm_local.utils import random_string_gen
from llm_local.pi_agent_base import create_agent_dir, has_connection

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
    parser.add_argument("--env", nargs="+", help="env vars", default=[])
    args = parser.parse_args()
    return args

if __name__ == "__main__":

    args = build_args()

    # by having an independent create_agent_dir function, we can prepare the pi
    # directory locally first, then simply call the pi apps without worrying
    # about constructing the pi dir inside the container
    agent_dir = create_agent_dir(
                agent_dir=args.agent_dir,
                overwrite=args.overwrite,
                hostname=args.host,
                port=args.port,
                clone=args.clone
                )
    if not has_connection(agent_dir/".pi"):
        error_msg = f"Existing {agent_dir} doesn't work. "
        logger.error(error_msg)
        raise ValueError(error_msg)

    # Image readiness
    image_name = "localhost/pi-agent:dev"

    podman = Podman()
    if podman.has_image(image_name):
        print(f"podman has image {image_name}")
    else:
        print(f"podman doesn't have image {image_name}, build it now.")
        fpath = Path(__file__)
        container_path =fpath.parent.parent / "podman" / "agent"
        podman.build_image(
                image_name=image_name,
                build_dir=container_path,
                containerfile=container_path / "Containerfile"
                )

    # prepare mounts
    pod_agent_dir = Path("/workspace/agent")
    mounts = [f"{agent_dir.as_posix()}:{pod_agent_dir.as_posix()}"]

    # prepare envs
    envs = {}
    for e in args.env:
        k, v = e.split("=")
        envs[k] = v
    local_envs = os.environ.copy()
    for k,v in local_envs.items():
        if k.startswith("LLM_LOCAL"):
            envs[k] = v

    kv = {}
    prog = [
            "python", "-m", "llm_local.pi_tui",
            "--agent-dir", pod_agent_dir.as_posix()
            ]

    if args.model:
        prog.extend(["--model", args.model])

    envs["PI_CODING_AGENT_DIR"]=(pod_agent_dir/".pi").as_posix()
    podman.run(
            image=image_name,
            prog=prog,
            remove=True,
            interactive=True,
            mounts=mounts,
            env=envs,
            **kv
            )
    

