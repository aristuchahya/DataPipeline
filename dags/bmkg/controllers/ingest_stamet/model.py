from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, BigInteger, Date
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Province(Base):
    __tablename__ = 'province'
    __table_args__ = {"schema": "reference"}

    id = Column(String, primary_key=True)
    province = Column(String)

    cities = relationship("City", back_populates="province")

class City(Base):
    __tablename__ = 'city'
    __table_args__ = {"schema": "reference"}

    id = Column(String, primary_key=True)
    city = Column(String)
    province_code = Column(String, ForeignKey("reference.province.id"))

    province = relationship("Province", back_populates="cities")
    districts = relationship("District", back_populates="city")

class District(Base):
    __tablename__ = 'district'
    __table_args__ = {"schema": "reference"}

    id = Column(String, primary_key=True)
    district = Column(String)
    city_code = Column(String, ForeignKey("reference.city.id"))

    city = relationship("City", back_populates="districts")
    subdistricts = relationship("Subdistrict", back_populates="district")

class Subdistrict(Base):
    __tablename__ = 'subdistrict'
    __table_args__ = {"schema": "reference"}

    id = Column(String, primary_key=True)
    subdistrict = Column(String)
    district_code = Column(String, ForeignKey("reference.district.id"))

    district = relationship("District", back_populates="subdistricts")

class Bmkg(Base):
    __tablename__ = 'bmkg_sebaran_hotspot'
    __table_args__ = {"schema": "bronze"}

    id = Column(String, primary_key=True)
    subdistrict_code = Column(String, nullable=True)
    latitude = Column(Float)
    longitude = Column(Float)
    coordinat = Column(Geometry(geometry_type='POINT', srid=4326))
    date = Column(DateTime)
    satelit = Column(String)
    confidence = Column(Integer)
    
