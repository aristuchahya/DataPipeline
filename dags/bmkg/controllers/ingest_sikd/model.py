from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, BigInteger, Date
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Provinces(Base):
    __tablename__ = 'provinces_sikd'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    province_name = Column(String)

    cities = relationship("Cities", back_populates="province")

class Cities(Base):
    __tablename__ = 'cities_sikd'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    city_name = Column(String)
    province_code = Column(String, ForeignKey('public.provinces_sikd.id'))

    province = relationship("Provinces", back_populates="cities")
    subdistricts = relationship("Subdistricts", back_populates="city")
    rincian_dana = relationship("SikdRincianDana", back_populates="city_rincian")

class Subdistricts(Base):
    __tablename__ = 'subdistricts_sikd'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    subdistrict_name = Column(String)
    city_code = Column(String, ForeignKey('public.cities_sikd.id'))

    city = relationship("Cities", back_populates="subdistricts")
    rincian_detail_sub = relationship("SikdRincianDetail", back_populates="subdistrict")


class SikdRincianDana(Base):
    __tablename__ = 'sikd_kemenkeu_rincian_dana_desa'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    tahun = Column(Integer)
    kategori = Column(String)
    sub_kategori = Column(String)
    jumlah_desa = Column(Integer)
    alokasi = Column(BigInteger)
    city_code = Column(String, ForeignKey('public.cities_sikd.id'))

    city_rincian = relationship("Cities", back_populates="rincian_dana")

class SikdRincianDetail(Base):
    __tablename__ = 'sikd_kemenkeu_rincian_dana_desa_detail'
    __table_args__ = {"schema": "public"}

    id = Column(String, primary_key=True)
    alokasi_dasar = Column(BigInteger)
    alokasi_formula = Column(BigInteger)
    alokasi_afirmasi = Column(BigInteger)
    alokasi_kinerja = Column(BigInteger)
    total = Column(BigInteger)
    satuan = Column(String)
    subdistrict_code = Column(String, ForeignKey('public.subdistricts_sikd.id'))

    subdistrict = relationship("Subdistricts", back_populates="rincian_detail_sub")