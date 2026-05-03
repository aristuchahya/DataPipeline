import hashlib

from helpers.kafka import KafkaMessageConsumer
from helpers.postgres import PostgresSQLClient
from controllers.maritim.model import Base, BmkgMaritim, BmkgDetail
from controllers import Controllers
from sqlalchemy import text
import requests

class MaritimIngest(Controllers):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.postgres = PostgresSQLClient()
        self.topic = self.config.get("kafka", "topic")
        self.broker = self.config.get("kafka", "boostrap_servers")
    
    def generate_id(self, value):
        hash_object = hashlib.md5(value.encode())
        hex_dig = hash_object.hexdigest()
        return hex_dig

    def existing(self, session, model, obj_id):
        return session.query(model).filter(model.id == obj_id).first() is not None
    
    def get_provinces(self, query: str, level: str, parent_key: str = None):
        try:
            url = f"http://192.168.107.91:8939/v2/percolator/single/kemendagri/{level}/2024/1"
            params = {
                'query': query,
                'parent_key': parent_key,
                'mode': 'detail',
            }

            response = requests.get(url, params=params, verify=False)

            if response.status_code != 200:
                self.log.warning(f"API status {response.status_code} for {query}")
                return None

            res_json = response.json()

            return {
                "province": res_json.get("province_code"),
                "province_name": res_json.get("province_name"),
                "city": res_json.get("city_code"),
                "city_name": res_json.get("city_name"),
                "district": res_json.get("district_code"),
                "district_name": res_json.get("district_name"),
                "subdistrict": res_json.get("subdistrict_code"),
                "subdistrict_name": res_json.get("subdistrict_name"),
            }
            
        except Exception as e:
            self.log.error(f"Error searching data in Postgresql {query} - {parent_key}: {e}")
    
    