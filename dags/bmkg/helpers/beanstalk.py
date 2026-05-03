from greenstalk import DEFAULT_TUBE, Client
import srsly
import yaml
import asyncio
from configparser import ConfigParser

class Beanstalk:
    def __init__(self, config_path: str = "config.ini"):
        self.config = ConfigParser()
        self.config.read(config_path)
        config = self.config
        beanstalk_config = config['beanstalk']
        self.host = beanstalk_config['host']
        self.port = int(beanstalk_config['port'])
        self.client = Client((self.host, self.port))
        print(f"✅ Connected to Beanstalkd on {self.host}:{self.port}")

    def connect(self):
        try:
            self.client = Client((self.host, self.port))
            print(f"✅ Connected to Beanstalkd on {self.host}:{self.port}")
        except Exception as e:
            print(f"❌ Failed to connect to Beanstalkd: {e}")
            self.client = None

    async def send_job(self, data, tube: str = DEFAULT_TUBE, ttr: int = 60):
        
        try:
            if not self.client:
                self.connect()
            json_data = srsly.json_dumps(data)

            def _put_job():
                self.client.use(tube)
                self.client.put(json_data, delay=0, ttr=ttr)

            await asyncio.to_thread(_put_job)
            print(f"📦 Sent job to tube '{tube}': {json_data}")
            return True
        
        except BrokenPipeError:
            print("⚠️ Broken pipe detected, reconnecting...")
            self.connect()
            return await self.send_job(data, tube)

        except Exception as e:
            print(f"❌ Failed to send job to tube '{tube}': {e}")
            return False
        
    async def close(self):
        
        await asyncio.to_thread(self.client.close)
        print("🔌 Connection to Beanstalkd closed")
        