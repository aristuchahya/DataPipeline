from urllib.parse import urlparse
from datetime import datetime
from zoneinfo import ZoneInfo
from controllers import Controllers
from helpers import metadata
from helpers.metadata import Metadata
from fake_useragent import UserAgent
import requests
import json
import time

from helpers.rabbitmq import RabbitMQ

class Base(Controllers):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.base_url = "https://maritim.bmkg.go.id/cuaca/perairan"
        ua = UserAgent()
        self.headers = {
            'accept': '*/*',
            'accept-language': 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7',
            'user-agent': ua.random
        }
        self.metadata = Metadata()
        self.rabbit = RabbitMQ()

    def get_data(self, slug: str):
        try:
            params = {
                'slug' : slug
            }
            response = requests.get('https://maritim.bmkg.go.id/api/perairan', params=params, headers=self.headers)

            if response.status_code == 200:
                return response.json()
        except Exception as e:
            self.log.error(f"Error get data: {e}")
            return None
    
    def convert_to_wib(self, time):
        try:
            dt_utc = datetime.strptime(time, "%Y-%m-%d %H:%M %Z").replace(
                tzinfo=ZoneInfo("UTC")
            )

            # convert ke WIB
            dt_wib = dt_utc.astimezone(ZoneInfo("Asia/Jakarta"))
            return dt_wib.strftime("%Y-%m-%d %H:%M WIB")
        except Exception as e:
            self.log.error(f"Error convert to WIB: {e}")
    
    async def pusher(self):
        try:
            with open("wilayah.json", "r") as f:
                wilayah = json.load(f)
            
            for item in wilayah:
                self.output.put(json.dumps(item))
                self.log.success(f"Send to beanstalk {item}")
        except Exception as e:
            self.log.error("Error send to beanstalk", e)

        
    async def handler(self, job: dict):
        # with open("downloads/maritim.json", "r") as f:
        #     data = json.load(f)

        province = job.get("province_name")
        # area_name = job.get("area_name")
        area_slug = job.get("area_slug")


        if province == "Indonesia":
            country = "Indonesia"
            province = ""
        else:
            country = "Indonesia"

        data = self.get_data(area_slug)

        data["province_name"] = province
        data["country"] = country
        
        issued = data.get("issued")
        valid_from = data.get("valid_from")
        valid_to = data.get("valid_to")

        issued = self.convert_to_wib(issued)
        valid_from = self.convert_to_wib(valid_from)
        valid_to = self.convert_to_wib(valid_to)

        data["issued"] = issued
        data["valid_from"] = valid_from
        data["valid_to"] = valid_to

        for item in data.get("forecast_day1"):
            times = item.get("time")
            times = self.convert_to_wib(times)
            item["time"] = times
        
        del data["forecast_day2-4"]

        self.output.put(json.dumps(data).encode('utf-8'))
        self.log.success(f"✅ Berhasil simpan {area_slug} data ke kafka")
        
        # with open(f"downloads/{area_slug.replace('-', '_')}.json", "w") as f:
        #     json.dump(data, f, indent=2)
        # self.log.success(f"✅ Berhasil menyimpan data ke local {area_slug}.json")

        domain = urlparse(self.base_url).netloc
        metadata = self.metadata.generate(
            link=f"{self.base_url}/{area_slug}",
            tags=[domain, 'deskriptif', 'pemerintah'],
            source=domain,
            title=f"Daftar Cuaca Perairan di Indonesia yang di dukung oleh informasi BMKG",
            category="Meteorologi Maritim",
            path_data="sc-maritim-bmkg-perairan",
            path=["sc-maritim-bmkg-perairan"],
            region='Indonesia',
            level='Nasional',
            schedule_interval='daily',
            crawl_method='API',
            content_type=['json'],
            file_size=0
        )

        # message = json.dumps(metadata)
        # self.rabbit.send('portal.request', 'portal.request.se', message)
        # self.log.success(f"✅ Success send metadata to RabbitMQ {metadata.get('link')}")

        time.sleep(1)
        

    
