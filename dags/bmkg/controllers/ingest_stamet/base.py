from datetime import datetime
import hashlib
import json
import re
import requests
from controllers import Controllers
from controllers.ingest_stamet.model import Bmkg, Base
from helpers.kafka import KafkaMessageConsumer
from helpers.postgres import PostgresSQLClient
from geoalchemy2.elements import WKTElement
from sqlalchemy import text


class BmkgIng(Controllers):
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
    
    def get_by_coordinate(self, lat, lon):
        try:
            params = {
                "latitude" : lat,
                "longitude" : lon
            }

            response = requests.get("http://192.168.107.91:8939/v2/coordinates/single/kemendagri/2024/1", params=params, verify=False)

            if response.status_code != 200:
                self.log.warning(f"API status {response.status_code} for {lat} - {lon}")
                return None

            res_json = response.json()

            return res_json
        except Exception as e:
            self.log.error(f"Error searching data in Postgresql {lat} - {lon}: {e}")
    
    def get_coordinate_by_bps(self, lat, lon):
        try:
            params = {
                "latitude" : lat,
                "longitude" : lon
            }

            response = requests.get("http://192.168.107.91:8939/v2/coordinates/single/bps", params=params, verify=False)
            if response.status_code != 200:
                self.log.warning(f"API status {response.status_code} for {lat} - {lon}")
                return None
            res_json = response.json()
            return res_json
        except Exception as e:
            self.log.error(f"Error searching data in Bps {lat} - {lon}: {e}")
    
    def get_by_nominatim(self, query: str):
        try:
            params = {
                'key': query,
            }

            response = requests.get("http://192.168.107.91:8939/nominatim", params=params, verify=False)

            if response.status_code == 200:
                res_json = response.json()
                result = res_json.get("result")

                return result
        except Exception as e:
            self.log.error(f"Error searching data in Nominatim {query}: {e}")
    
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
    
    def normalize_wilayah(self, text: str, prefix_patterns: list[tuple]) -> str:
        """Normalize wilayah name dengan prefix replacement."""
        for pattern, replacement in prefix_patterns:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text.title()
    
    def normalize_kabupaten(self, name: str) -> str:
        name = self.normalize_wilayah(name, [
            (r'^KAB\.?\s+', 'KABUPATEN '),
            (r'^KOTA\s+', 'KOTA '),
        ])

        # Rapikan semua spasi berlebih jadi 1 spasi
        name = re.sub(r'\s+', ' ', name).strip().upper()

        # Tambahkan prefix jika belum ada
        if not re.match(r'^(KABUPATEN|KOTA)\s+', name, re.IGNORECASE):
            name = f"KABUPATEN {name}"

        return name
    
    async def insert_wilayah(self, session, lat, lon):
        try:
            key = (lat, lon)

            if key in self.wilayah_cache:
                return self.wilayah_cache[key]

            regency = self.get_by_coordinate(lat, lon)

            if not regency:
                return None

            province_code = regency.get("province_code") or regency.get("province")
            province = regency.get("province_name")

            city_code = regency.get("city") or regency.get("city_code")
            city_name = regency.get("city_name")
            city = self.normalize_kabupaten(city_name)

            district_code = regency.get("district") or regency.get("district_code")
            district_name = regency.get("district_name")

            subdistrict_code = regency.get("subdistrict") or regency.get("subdistrict_code")
            subdistrict_name = regency.get("subdistrict_name")

            if not subdistrict_code:
                self.log.warning(
                    f"Subdistrict tidak ditemukan dari sumber utama untuk ({lat}, {lon}), fallback ke BPS"
                )
                bps_result = self.get_coordinate_by_bps(lat, lon)
                if bps_result:
                    province_code = bps_result.get("province_code")
                    province = bps_result.get("province_name")
                    city_code = bps_result.get("city_code")
                    city = bps_result.get("city_name")
                    district_code = bps_result.get("district_code")
                    district_name = bps_result.get("district_name")
                    subdistrict_code = bps_result.get("subdistrict_code")
                    subdistrict_name = bps_result.get("subdistrict_name")
            
            if not subdistrict_code:
                self.log.error(f"Gagal resolve wilayah untuk ({lat}, {lon}), skip insert")
                return None

            from sqlalchemy.dialects.postgresql import insert

            session.execute(
                insert(Province).values({
                    "id": province_code,
                    "province": province
                }).on_conflict_do_nothing()
            )

            session.execute(
                insert(City).values({
                    "id": city_code,
                    "city": city,
                    "province_code": province_code
                }).on_conflict_do_nothing()
            )

            session.execute(
                insert(District).values({
                    "id": district_code,
                    "district": district_name,
                    "city_code": city_code
                }).on_conflict_do_nothing()
            )

            session.execute(
                insert(Subdistrict).values({
                    "id": subdistrict_code,
                    "subdistrict": subdistrict_name,
                    "district_code": district_code
                }).on_conflict_do_nothing()
            )

            self.wilayah_cache[key] = subdistrict_code
            self.log.success(f"Data wilayah berhasil disimpan untuk koordinat ({lat}, {lon}) {province} {city} {district_name} {subdistrict_name}.")

            return subdistrict_code
        except Exception as e:
            self.log.error(f"Gagal menyimpan data wilayah untuk koordinat ({lat}, {lon}): {str(e)}")
            return None
    
    async def insert_data_bulk(self, data_list: list[dict]):
        session = self.postgres.get_session()
        try:
            payloads = []

            data_bmkg = data_list.get("data", [])
            for data in data_bmkg:
                latitude = data.get("lat")
                longitude = data.get("lon")
                tanggal = data.get("tanggal")
                waktu = data.get("waktu")

                dt = datetime.strptime(f"{tanggal} {waktu}", "%d/%m/%Y %H.%M")
                date = dt.strftime("%Y-%m-%d %H:%M:%S")

                subdistrict_code = await self.insert_wilayah(session=session, lat=latitude, lon=longitude)
                id_bmkg = self.generate_id(f"{subdistrict_code}-{date}")
                payloads.append({
                    "id": id_bmkg,
                    "subdistrict_code": subdistrict_code,
                    "latitude": latitude,
                    "longitude": longitude,
                    "coordinat": f'POINT({longitude} {latitude})' if longitude is not None and latitude is not None else None,
                    "date": date,
                    "satelit": data.get("satelit"),
                    "confidence": data.get("confidence")
                })

                from sqlalchemy.dialects.postgresql import insert
            stmt = insert(Bmkg).values(payloads)
            stmt = stmt.on_conflict_do_nothing(index_elements=['id'])

            session.execute(stmt)
            session.commit()

            self.log.success(f"Data berhasil masuk database dengan jumlah {len(payloads)}")
        except Exception as e:
            self.log.error(f"Error saat insert bulk {e}")

    def handle_message(self, message):
        
            if not message:
                self.log.warning("Data kosong dari kafka")
                return
            return message
        

    
    async def main(self):
        self.postgres.test_connection()
        with self.postgres.engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS reference"))

        Base.metadata.create_all(bind=self.postgres.engine)

        consumer = KafkaMessageConsumer(
            topic=self.topic,
            bootstrap_servers=self.broker,
            group_id="consumer-bmkg-stamet"
        )

        # with open("downloads/hotspot.json", "r") as f:
        #     data = json.load(f)

        for message in consumer.listen(self.handle_message):
        
            await self.insert_data_bulk(message)
            


