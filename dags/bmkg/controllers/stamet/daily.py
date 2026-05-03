from urllib.parse import urlparse
from datetime import datetime, timedelta
from controllers.stamet.base import Base
import json

class Historical(Base):
    
    def save_100(self, result, name="data_batch"):
        import math

        data = result.get("data", [])
        provinsi = result.get("provinsi")
        tinggi = result.get("tinggi")
        sedang = result.get("sedang")
        rendah = result.get("rendah")

        total_batch = math.ceil(len(data) / 100)

        for i in range(total_batch):
            start = i * 100
            end = start + 100
            batch = data[start:end]
            batch = {
                "provinsi" : provinsi,
                "tinggi" : tinggi,
                "sedang" : sedang,
                "rendah" : rendah,
                "data" : batch
            }

            name_file = f"{name}_{i+1}.json"
            # with open(f"downloads/{name_file}", "w") as f:
            #     json.dump(batch, f, indent=2)
            
            self.output.put(json.dumps(batch).encode('utf-8'))
            
            self.log.success(f"✅ Berhasil simpan {len(batch.get('data', []))} data ke {name_file}")


    async def main(self):
        with open("bmkg/downloads/hotspot.json", "r") as f:
            data = json.load(f)

        self.save_100(data)

        start_date = '2024-01-01'
        end_date = '2026-04-30'

        # data = self.get_data(start_date, end_date)

        # enrich = self.enrich_data(data)

        # if enrich:
        #     with open("downloads/hotspot.json", "w") as f:
        #         json.dump(enrich, f, indent=2)

        #     self.log.success(f"✅ Berhasil menyimpan data ke local hotspot.json")

        domain = urlparse(self.base_url).netloc
        metadata = self.metadata.generate(
            link=f"{self.base_url}&tgl_awal={start_date}&tgl_akhir={end_date}",
            tags=[domain, 'deskriptif', 'pemerintah'],
            source=domain,
            title=f"Peta Sebaran Titik Panas / Hotspot di Riau",
            category="Hutan",
            path_data="sc-stamet-riau-bmkg",
            path=["sc-stamet-riau-bmkg"],
            region='Indonesia',
            level='Nasional',
            schedule_interval='daily',
            crawl_method='HTML Scrapping',
            content_type=['json'],
            file_size=0
        )

        # message = json.dumps(metadata)
        # self.rabbit.send('portal.request', 'portal.request.se', message)
        # self.log.success(f"✅ Success send metadata to RabbitMQ {metadata.get('link')}")

        #     with open("metadata/hotspot.json", "w") as f:
        #         json.dump(metadata, f, indent=2)

        #     self.log.success(f"✅ Berhasil menyimpan metadata ke local hotspot.json")

class Daily(Base):

    async def main(self):
        end_date = datetime.today().strftime("%Y-%m-%d")
        start_date = (datetime.today() - timedelta(days=1)).strftime("%Y-%m-%d")

        data = self.get_data(start_date, end_date)

        enrich = self.enrich_data(data)

        if enrich:
            # with open("downloads/hotspot.json", "w") as f:
            #     json.dump(enrich, f, indent=2)

            # self.log.success(f"✅ Berhasil menyimpan data ke local hotspot.json")

            self.output.put(json.dumps(enrich).encode('utf-8'))
            self.log.success(f"✅ Berhasil simpan {end_date} data ke queue")

            domain = urlparse(self.base_url).netloc
            metadata = self.metadata.generate(
                link=f"{self.base_url}&tgl_awal={start_date}&tgl_akhir={end_date}",
                tags=[domain, 'deskriptif', 'pemerintah'],
                source=domain,
                title=f"Peta Sebaran Titik Panas / Hotspot di Riau",
                category="Hutan",
                path_data="sc-stamet-riau-bmkg",
                path=["sc-stamet-riau-bmkg"],
                region='Indonesia',
                level='Nasional',
                schedule_interval='daily',
                crawl_method='HTML Scrapping',
                content_type=['json'],
                file_size=0
            )

            # message = json.dumps(metadata)
            # self.rabbit.send('portal.request', 'portal.request.se', message)
            # self.log.success(f"✅ Success send metadata to RabbitMQ {metadata.get('link')}")



        