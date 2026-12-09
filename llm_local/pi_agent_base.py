import shutil
import os
import json
import jinja2
from pathlib import Path
import logging
from pi_agent.coding import PiClient
from pi_agent.errors import PiCommandError


from llm_local.ping_vllm import create_models_json_from_host_n_port
from llm_local.utils import random_string_gen

logger = logging.getLogger(__name__)

def create_agent_dir(
        agent_dir=None, 
        overwrite=False, 
        hostname=None, 
        port=None,  
        clone=None,
        ):
    """Prepare a agent_dir that pi_agent_base can use directly

    Note: This is kind of like a constructor, but it works with filesystems
    directly rathar than data structures

    This sets up the base directory structure. For skills and system prompts,
    work can be done with other functions. This function provides a minimally
    useful pi directory
    """

    if agent_dir is None:
        agent_dir = f"./tmp_agents/pi-{random_string_gen(6)}"
    agent_dir = Path(agent_dir).resolve()
    # use .pi so it's more straightforward to clone system .pi 
    pi_coding_agent_dir: Path = Path(agent_dir/".pi")
    models_json_path = pi_coding_agent_dir/"models.json"
    auth_json_path = pi_coding_agent_dir/"auth.json"
    workspace_dir: Path = Path(agent_dir/"workspace")

    if not agent_dir.exists():
        agent_dir.mkdir(parents=True)
        pi_coding_agent_dir.mkdir(parents=True)
        workspace_dir.mkdir(parents=True)

        # write models.json
        write_auth(models_json_path, hostname, port, clone)

    elif agent_dir.exists() and overwrite == True:
        models_json_path.unlink(missing_ok=True)
        pi_coding_agent_dir.mkdir(exist_ok=True, parents=True)
        write_auth(models_json_path, hostname, port, clone)

    elif agent_dir.exists() and overwrite == False:
        if not (models_json_path.exists() or auth_json_path.exists()):
            raise FileNotFoundError(f"No models.json or auth.json in {pi_coding_agent_dir}")
        if not workspace_dir.exists():
            workspace_dir.mkdir(parents=True)

    return agent_dir

def write_auth(models_json_path, host, port, clone):
    if not (host is None or port is None):
        write_models_json_with_host_port(models_json_path, host, port)

    elif clone is not None:
        # Clone auth.json first
        no_auth=False
        no_model=False
        auth_json_path=models_json_path.parent / "auth.json"
        try:
            clone_auth_json(auth_json_path, clone)
        except AssertionError:
            no_auth = True
        
        try:
            clone_models_json(models_json_path, clone)
        except AssertionError:
            no_model = True

        if no_model and no_auth:
            raise AssertionError("No auth.json and no models.json")

    else:
        raise ValueError("Must provide (host, port), or clone dir")

def write_models_json_with_host_port(models_json_path, host, port):
    models_json_str = create_models_json_from_host_n_port(host, port)
    with open(models_json_path, 'w') as f:
        f.write(models_json_str)

def clone_auth_json(auth_json_path, clone):
    clone_agent_dir = Path(clone).resolve()
    clone_auth_json = clone_agent_dir/".pi"/"auth.json"
    assert clone_auth_json.exists(), f"{clone_auth_json} does not exist"
    shutil.copy2(clone_auth_json, auth_json_path)

def clone_models_json(models_json_path, clone):
    clone_agent_dir = Path(clone).resolve()
    clone_model_json = clone_agent_dir/".pi"/"models.json"
    assert clone_model_json.exists(), f"{clone_model_json} does not exist"
    shutil.copy2(clone_model_json, models_json_path)

def has_connection(pi_coding_agent_dir):
    """
    pi_agent.errors.PiCommandError
    """
    envs = os.environ.copy()
    envs["PI_CODING_AGENT_DIR"] = pi_coding_agent_dir.as_posix()
    with PiClient(no_session=True, env=envs) as pi:
        try:
            result = pi.run("hi this is a test for connection")
            print(result.text.strip())
            return True
        except PiCommandError:
            logger.error("Pi directory not usable")
            return False

# starting an agent requires bare minimum the pi dir. 
# Reading model info to start pi agent is an additional step 
class PiAgentBase:
    """

    There are three keys things for pi coding agent:
    - its workspace, or working directory
    - PI_CODING_AGENT_DIR, where it stores model configurations, system prompt,
      skills and extensions
    - models.json

    The full agent will be stored in an agent directory. If a name is give, then
    it will use that name, if not, it will be given a random name

    This class takes a directory for agent dir, and a models_json str that will
    be written to the pi_dir. 

    If agent_dir does not exist, a new one will be created. 

    If the agent_dir already exists, we will reuse the agent dir, resume the
    agent, so its history will be recovered.
    """

    def __init__(
            self, 
            agent_dir=None, 
            overwrite=False, 
            hostname=None, 
            port=None,  
            clone=None,
            ):

        self.agent_dir = create_agent_dir(
                            agent_dir=agent_dir,
                            overwrite=overwrite,
                            hostname=hostname,
                            port=port,
                            clone=clone
                            )
        self.pi_coding_agent_dir = self.agent_dir / ".pi"
        self.workspace_dir = self.agent_dir / "workspace"

    def check_connection(self):
        if has_connection(self.pi_coding_agent_dir):
            logger.info("Pi Agent established good connection")
        else:
            error_msg = f"Existing {agent_dir} doesn't work. "
            logger.error(error_msg)
            raise ValueError(error_msg)

if __name__ == "__main__":
    pi_agent = PiAgentBase(
            agent_dir=None,
            hostname="nid200261",
            port=8899)
    # envs = os.environ.copy()
    # # envs["PI_CODING_AGENT_DIR"] = self.pi_coding_agent_dir.as_posix()
    # envs["PI_CODING_AGENT_DIR"] = "./debug_agent/pi/"

    # with PiClient(no_session=True, env=envs) as pi:
    #     result = pi.run("hi")
    #     print(result.text)
    #     breakpoint()
