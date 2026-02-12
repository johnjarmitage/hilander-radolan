#!/usr/bin/env python
# coding: utf-8

import os
os.environ['GDAL_DATA'] = '/work/armitagj/mambaforge/envs/hilander/share/proj/'
os.environ['PROJ_LIB'] = '/work/armitagj/mambaforge/envs/hilander/share/proj/'

import pyradolan

import wradlib as wrl
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
import geopandas as gpd
import shapely
import rasterio as rio

from datetime import datetime


# Get coordinates of RADOLAN data
epsg = 32632
x, y = pyradolan.get_radolan_coordinates(epsg=epsg)

# Get shape file of catchment
gdf = gpd.read_file('./catchments/Ahr_DEM_outline_20m.shp')
coords = shapely.get_coordinates(gdf.geometry.boundary[1])

# Do the job
recover_past_years = False
timestep = 'hourly' # or 'daily'
url_historical = f'https://opendata.dwd.de/climate_environment/CDC/grids_germany/{timestep}/radolan/historical/bin'
years = np.arange(2024, 2025)  
months = np.arange(1, 13)
savepath = f'/home/irsrvshare3/R16/hydrogeom/hilander/radolan_data/{timestep}'

mask = pyradolan.make_mask(coords, x, y)

if recover_past_years:
    for year in years:
        for month in months:       
            pyradolan.get_data(url_historical, year, month)
            pyradolan.data2raster(savepath, year, month, mask, x, y, epsg=epsg) 
            pyradolan.clean_up()

get_this_year = True
url_recent = f'https://opendata.dwd.de/climate_environment/CDC/grids_germany/{timestep}/radolan/recent/bin'
year = 2025 # datetime.now().year -- 2026 is not here yet
months = np.arange(11, 12)
if get_this_year:
    for month in months:       
        pyradolan.get_recent_data(url_recent, year, month, timestep)
        pyradolan.data2raster(savepath, year, month, timestep, mask, x, y, epsg=epsg)
        pyradolan.clean_up()