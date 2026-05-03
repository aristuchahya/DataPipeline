import hashlib
import re
import requests
from sqlalchemy import text
from controllers import Controllers
from helpers.postgres import PostgresSQLClient
from controllers.ingest_sikd.model import Base, Provinces, Cities, Subdistricts, SikdRincianDana, SikdRincianDetail
import json

class BaseSikd(Controllers):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.postgres = PostgresSQLClient()
        
    def generate_id(self, value):
        hash_object = hashlib.md5(value.encode())
        hex_dig = hash_object.hexdigest()
        return hex_dig

    def existing(self, session, model, obj_id):
        return session.query(model).filter(model.id == obj_id).first() is not None
    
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
        name = re.sub(r'\s+', ' ', name).strip().upper()
        if not re.match(r'^(KABUPATEN|KOTA)\s+', name, re.IGNORECASE):
            name = f"KABUPATEN {name}"

        return name
    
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

    async def insert_city_only(self, city):
        session = self.postgres.get_session()
        try:
            wilayah = self.get_provinces(query=city, level="city", parent_key=None)
            if wilayah is None:
                wilayah = self.get_by_nominatim(query=city)
            
            if wilayah is None:
                self.log.warning(f"Wilayah tidak ditemukan {city}")
                return None
            
            province_code = wilayah.get("province") or wilayah.get("province_code")
            province_name = wilayah.get("province_name")

            city_code = wilayah.get("city") or wilayah.get("city_code")
            city_name = wilayah.get("city_name")

            if not self.existing(session, Provinces, province_code):
                session.add(Provinces(
                    id=province_code,
                    province_name=province_name
                ))

            if not self.existing(session, Cities, city_code):
                session.add(Cities(
                    id=city_code,
                    city_name=city_name,
                    province_code=province_code
                ))

            session.commit()

            return {
                "province_code": province_code,
                "city_code": city_code
            }
        except Exception as e:
            session.rollback()
            self.log.error(f"Error insert data wilayah city only {e}")
        finally:
            session.close()

    async def insert_wilayah(self, subdistrict, city):
        session = self.postgres.get_session()
        try:
            wilayah = self.get_provinces(query=subdistrict, level="subdistrict", parent_key=city)
            combine = f"{subdistrict}, {city}"
            if wilayah is None:
                wilayah = self.get_by_nominatim(query=combine)
            
            if wilayah is None:
                self.log.warning(f"Wilayah tidak ditemukan {subdistrict}")
                return None
            
            province_code = wilayah.get("province") or wilayah.get("province_code")
            province_name = wilayah.get("province_name")

            city_code = wilayah.get("city") or wilayah.get("city_code")
            city_name = wilayah.get("city_name")

            subdistrict_code = wilayah.get("subdistrict") or wilayah.get("subdistrict_code")
            subdistrict_name = wilayah.get("subdistrict_name")

            if not self.existing(session, Provinces, province_code):
                session.add(Provinces(
                    id=province_code,
                    province_name=province_name
                ))

        
            if not self.existing(session, Cities, city_code):
                session.add(Cities(
                    id=city_code,
                    city_name=city_name,
                    province_code=province_code
                ))

            # Insert subdistrict jika belum ada
            if not self.existing(session, Subdistricts, subdistrict_code):
                session.add(Subdistricts(
                    id=subdistrict_code,
                    subdistrict_name=subdistrict_name,
                    city_code=city_code
                ))

            session.commit()

            self.log.success(f"✅ Berhasil simpan / cek wilayah {subdistrict}")

            return {
                "province_name": province_name,
                "province_code": province_code,
                "city_name": city_name,
                "city_code": city_code,
                "subdistrict_name": subdistrict_name,
                "subdistrict_code": subdistrict_code
            }
        except Exception as e:
            session.rollback()
            self.log.error(f"Error insert data wilayah {e}")
    
        finally:
            session.close()
    
    
    def normalize_text(self, text: str):
        return re.sub(r'\s*\([^)]*\)', '', re.sub(r'^\s*[\dIVXLCDM]+\.\s*', '', text))
    
    def clean_bigint(self, val):
        if val is None:
            return None
        return int(val.replace(".", ""))

    async def insert_data(self, data: dict):
        session = self.postgres.get_session()
        try:
            tahun = data.get("tahun")
            kabupaten = data.get("pemda")
            kabupaten = self.normalize_kabupaten(kabupaten)
            wilayah_awal = await self.insert_city_only(kabupaten)
            city_code = wilayah_awal.get("city_code")

            data_rincian_detail = data.get("rincian_dana_desa", [])
            data_rincian = data.get("rincian", [])

            for rincian in data_rincian:
                kategori = rincian.get("uraian")
                if kategori != None:
                    kategori = self.normalize_text(kategori)

                sub_kategori = rincian.get("sub_uraian")
                if sub_kategori != None:
                    sub_kategori = self.normalize_text(sub_kategori)
                
                
                jumlah_desa = rincian.get("jumlah_desa")
                alokasi = rincian.get("alokasi")
                if jumlah_desa and alokasi == "-":
                    jumlah_desa = 0
                    alokasi = 0
                else:
                    alokasi = self.clean_bigint(alokasi)
                    jumlah_desa = int(jumlah_desa)
                
                id_rincian = self.generate_id(f"{tahun}-{kategori}-{sub_kategori}-{city_code}")
                if not self.existing(session, SikdRincianDana, id_rincian):
                    session.add(SikdRincianDana(
                        id=id_rincian,
                        tahun=tahun,
                        kategori=kategori,
                        sub_kategori=sub_kategori,
                        jumlah_desa=jumlah_desa,
                        alokasi=alokasi,
                        city_code=city_code
                    ))
            
            for rincian_det in data_rincian_detail:
                desa_raw = rincian_det.get("desa")
                subdistrict_code, subdistrict_name = re.split(r'\s*-\s*', desa_raw, maxsplit=1)
                subdistrict_name = subdistrict_name.upper()
                alokasi_dasar =self.clean_bigint(rincian_det.get("alokasi_dasar")) 
                alokasi_formula = self.clean_bigint(rincian_det.get("alokasi_formula"))
                alokasi_afirmasi = self.clean_bigint(rincian_det.get("alokasi_afirmasi"))
                alokasi_kinerja = self.clean_bigint(rincian_det.get("alokasi_kinerja"))
                total = self.clean_bigint(rincian_det.get("total"))
                id_detail = self.generate_id(f"{subdistrict_code}-{subdistrict_name}")

                if not self.existing(session, Subdistricts, subdistrict_code):
                    session.add(Subdistricts(
                        id=subdistrict_code,
                        subdistrict_name=subdistrict_name,
                        city_code=city_code
                    ))
                
                if not self.existing(session, SikdRincianDetail, id_detail):
                    session.add(SikdRincianDetail(
                        id=id_detail,
                        alokasi_dasar=alokasi_dasar,
                        alokasi_formula=alokasi_formula,
                        alokasi_afirmasi=alokasi_afirmasi,
                        alokasi_kinerja=alokasi_kinerja,
                        total=total,
                        satuan= "Ribuan Rupiah",
                        subdistrict_code=subdistrict_code
                    ))
                
            session.commit()
            self.log.success(f"✅ Berhasil simpan / cek data {subdistrict_name} - {kabupaten}")
        
        except Exception as e:
            session.rollback()
            self.log.error(f"Error insert data {e}")
    
        finally:
            session.close()
    
    async def main(self):
        self.postgres.test_connection()
        with self.postgres.engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))

        Base.metadata.create_all(bind=self.postgres.engine)
        # with open("downloads/aceh_barat.json", "r") as f:
        #     data = json.load(f)
        
        from s3 import S3
        s3_path = "s3://datalake/data/statistics/sikd_kemenkeu/rincian_dana_desa/2025/"

        s3_files = S3.get_list_files(s3_path.replace("s3://datalake/", ""))

        for file in s3_files:
            if file.endswith(".json") and "/json/" in file:
                data = S3.get_read_file(file)
                await self.insert_data(data)

        # await self.insert_data(data)


