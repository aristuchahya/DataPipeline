from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, BigInteger, Date
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class BmkgMaritim(Base):
    __tablename__ = 'bmkg_maritime_cuaca_perairan'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    code = Column(String)
    name = Column(String)
    no_surat = Column(String)
    alamat_stasiun = Column(String)
    nama_prakirawan = Column(String)
    nama_stasiun = Column(String)
    telp_stasiun = Column(String)
    email_stasiun = Column(String)
    issued = Column(DateTime)
    valid_from = Column(DateTime)
    valid_to = Column(DateTime)
    country = Column(String)
    province = Column(String)
    province_code = Column(String)

    detail = relationship("BmkgDetail", back_populates="bmkg_maritim")


class BmkgDetail(Base):
    __tablename__ = 'bmkg_maritime_cuaca_perairan_detail'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    date = Column(DateTime)
    weather = Column(String)
    temp_avg = Column(Float)
    wind_from = Column(Float)
    wind_speed = Column(Float)
    wind_speed_unit = Column(String)
    wind_gust = Column(Float)
    wave_cat = Column(String)
    wave_height = Column(Float)
    wave_height_unit = Column(String)
    current_to = Column(String)
    current_speed = Column(Float)
    current_speed_unit = Column(String)
    bmkg_maritim_id = Column(String, ForeignKey('public.bmkg_maritime_cuaca_perairan.id'))

    bmkg_maritim = relationship("BmkgMaritim", back_populates="detail")
