from abc import ABC
from helpers.output import Output
from helpers.input import Input
from loguru import logger
from configparser import ConfigParser

class Controllers(ABC):

    job : dict = {}
    def __init__(self, *args, **kwargs):
        
        self.log = logger
        self.config = ConfigParser()
        self.config_path = "/opt/airflow/dags/bmkg/config.ini"
        self.config.read(self.config_path)
        print("config path =", self.config_path)
        print("files read =", self.config.read(self.config_path))
        print("sections =", self.config.sections())
        kwargs["config"] = self.config

        if kwargs.get("input"):
            self.input_name = kwargs.get("input")
            self.source_name = kwargs.get("source")
            self.input = Input(*args, **kwargs)
        else:
            self.input = None

        if kwargs.get("destination"):
            self.output_name = kwargs.get("output")
            self.destination_name = kwargs.get("destination")
            self.output = Output(*args, **kwargs)

    async def main(self):

        jobs = self.input or [{}]

        for job in jobs:
            if not job:
                self.log.info(f"No jobs available")
                continue
            self.job = job
            try:
                await self.handler(job)
            except Exception as e:
                self.log.error(e)
                self.input.exception_handler(e, action="bury")

    
    async def handler(self, job: dict):
        pass


