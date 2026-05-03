# DE-Merge-Aristu



## Getting started

To make it easy for you to get started with GitLab, here's a list of recommended next steps.

Already a pro? Just edit this README.md and make it your own. Want to make it easy? [Use the template at the bottom](#editing-this-readme)!

## Add your files

- [ ] [Create](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#create-a-file) or [upload](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#upload-a-file) files
- [ ] [Add files using the command line](https://docs.gitlab.com/ee/gitlab-basics/add-file.html#add-a-file-using-the-command-line) or push an existing Git repository with the following command:

```
cd existing_repo
git remote add origin http://git.blackeye.id/aristu/de-merge-aristu.git
git branch -M master
git push -uf origin master
```

# Data Pipeline Crawling dengan Kafka, Airflow, dan PostgreSQL

## 📌 Deskripsi Project

Project ini merupakan implementasi **data pipeline** untuk proses crawling data secara terjadwal menggunakan **Apache Airflow**, pengiriman data hasil crawling ke **Apache Kafka** sebagai message broker, kemudian melakukan ingest data ke dalam **PostgreSQL** sebagai data warehouse/storage.

Pipeline ini dirancang agar scalable, asynchronous, dan mudah dikembangkan untuk kebutuhan data engineering maupun data analytics.

---

## 🏗️ Arsitektur Pipeline

```text
                +-------------------+
                | Apache Airflow    |
                | Scheduler & DAG   |
                +---------+---------+
                          |
                          v
                +-------------------+
                | Web Crawling Job  |
                | (Python Scraper)  |
                +---------+---------+
                          |
                          v
                +-------------------+
                | Apache Kafka      |
                | Message Broker    |
                +---------+---------+
                          |
                          v
                +-------------------+
                | Kafka Consumer    |
                | Data Ingestion    |
                +---------+---------+
                          |
                          v
                +-------------------+
                | PostgreSQL        |
                | Data Storage      |
                +-------------------+

## 🚀 Tech Stack

- Python
- Apache Airflow
- Apache Kafka
- PostgreSQL
- Docker & Docker Compose
- BeautifulSoup / Requests

---

## 📂 Struktur Project

```bash
project-data-pipeline/
│
├── dags/
│   └── scheduling.py
|   └── ingest.py
|   └── bmkg/
|   └── pyproject.toml
|   └── uv.lock
|
├── logs/
|
├── config/
│   └── crawler.py
|
├── .dockerigonere
├── .gitignore
├── docker-compose.yml
├── Dockerfile
└── README.md

```

---

## ⚙️ Pipeline Workflow

### 1. Scheduling with Airflow

Apache Airflow runs crawling jobs based on predefined schedules.

Examples:
- Hourly crawling
- Daily crawling
- Real-time batch crawling

---

### 2. Web Crawling Process

The crawler script fetches data from websites or APIs and performs basic preprocessing.

Example output:

```json
{
  "provinsi": "Riau",
  "tinggi": 770,
  "sedang": 8342,
  "rendah" : 4170,
  "data" : [
    {
        "lat": "1.441400",
        "lon": "101.824200",
        "confidence": 8,
        "kabupaten": "KAB. BENGKALIS",
        "kecamatan": "BUKIT BATU",
        "satelit": "TERRA",
        "tanggal": "23/05/2025",
        "waktu": "09.47"
    }
  ]
}
```

---

### 3. Publish Data to Kafka

The crawling result is sent to a Kafka topic using a Kafka producer.

Example topic:

```bash
test-aristu
```

---

### 4. Kafka Consumer Processing

Kafka consumers read messages from the topic and process the data before inserting it into PostgreSQL.

---

### 5. Data Ingestion into PostgreSQL

Processed data is stored in PostgreSQL for analytics and reporting purposes.

Example schema:

```sql
CREATE TABLE crawling_data (
    id SERIAL PRIMARY KEY,
    latitude FLOAT,
    longitude FLOAT,
    date DATETIME,
    satelit TEXT,
    confidence INTEGER
);
```

---

## 🐳 Running the Project with Docker

### Clone Repository

```bash
git clone https://github.com/username/project-data-pipeline.git

cd project-data-pipeline
```

---

### Start Docker Services

```bash
sudo docker-compose up -d
```
---

## 📦 Running Services

The following services will run:

- Airflow Webserver
- Airflow Scheduler
- Kafka
- Zookeeper
- PostgreSQL
- Kafka Consumer

---

## 🔧 Environment Configuration

Example `config.ini` file:

```config
[postgresql]
username = airflow
password = airflow
dbname = airflow
host = postgres


[kafka]
topic = test-aristu
boostrap_servers = kafka:9092
```

---

## ▶️ Access Airflow

Open Airflow UI:

```bash
http://localhost:8080
```

Default credentials:

```bash
username: airflow
password: airflow
```

---

## 📊 Example Airflow DAG

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
from crawler.crawler import run_crawler

with DAG(
    dag_id='crawling_pipeline',
    start_date=datetime(2026, 1, 1),
    schedule_interval='@hourly',
    catchup=False
) as dag:

    crawl_task = PythonOperator(
        task_id='crawl_data',
        python_callable=run_crawler
    )

    crawl_task
```

---

## 📥 Kafka Producer Example

```python
from kafka import KafkaProducer
import json

producer = KafkaProducer(
    bootstrap_servers='kafka:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

data = {
    "title": "Example News",
    "url": "https://example.com"
}

producer.send('crawl-data-topic', value=data)
producer.flush()
```

---

## 📤 Kafka Consumer Example

```python
from kafka import KafkaConsumer
import json

consumer = KafkaConsumer(
    'crawl-data-topic',
    bootstrap_servers='kafka:9092',
    value_deserializer=lambda m: json.loads(m.decode('utf-8'))
)

for message in consumer:
    print(message.value)
```

---

## 🗄️ PostgreSQL Insert Example

```python
import psycopg2

conn = psycopg2.connect(
    host="postgres",
    database="pipeline_db",
    user="postgres",
    password="postgres"
)

cursor = conn.cursor()

cursor.execute("""
    INSERT INTO crawling_data(title, url)
    VALUES(%s, %s)
""", ("Example News", "https://example.com"))

conn.commit()
```

---

## 📈 Future Improvements

- Add monitoring with Prometheus & Grafana
- Implement retry mechanism and dead-letter queue in Kafka
- Add data validation layer
- Integrate Schema Registry
- Deploy using Kubernetes
- Add stream processing with Spark/Flink

---

## 🧪 Testing

```bash
pytest
```

---

## 👨‍💻 Author

Made with ❤️ by Aristu

