from urllib.parse import urlparse, urljoin
from helpers.metadata import Metadata
# from helpers.rabbitmq import RabbitMQ
import re
from bs4 import BeautifulSoup
import json
from controllers import Controllers
from fake_useragent import UserAgent
import requests

class Base(Controllers):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # self.rabbit = RabbitMQ()
        self.metadata = Metadata()
        self.base_url = "https://stamet-riau.bmkg.go.id/index.php?menu=cuaca&submenu=hotspot"
        ua = UserAgent()
        self.headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'accept-language': 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7',
            "User-Agent": ua.random
        }
    
    def enrich_data(self, data : list):
        try:
            tinggi = 0
            sedang = 0
            rendah = 0

            for item in data:
                confidence = item.get("confidence")
                if confidence >= 9:
                    tinggi += 1
                elif confidence == 8:
                    sedang += 1
                else:
                    rendah += 1
            
            combine = {
                "provinsi" : "Riau",
                "tinggi" : tinggi,
                "sedang" : sedang,
                "rendah" : rendah,
                "data" : data
            }
            
            return combine
        except Exception as e:
            self.log.error(f"Error enrich data: {e}")
            return None

    def get_data(self, start_date : str, end_date : str):
        try:
            params = {
                'menu': 'cuaca',
                'submenu': 'hotspot',
                'tgl_awal': start_date,
                'tgl_akhir': end_date,
            }
            response = requests.get("https://stamet-riau.bmkg.go.id/index.php", params=params, headers=self.headers)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                for script in soup.find_all("script"):
                    if script.string and "hotspotMapData" in script.string:
                        match = re.search(r'const\s+hotspotMapData\s*=\s*(\[[\s\S]*?\]);', script.string)
                        if match:
                            hotspot_data = json.loads(match.group(1))
                            return hotspot_data

        except Exception as e:
            self.log.error(f"Error get data: {e}")
            return None
    

