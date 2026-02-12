#!\bin\python

"""
pyradolan.py
This script downloads RADOLAN data from the DWD server, processes it, and saves it as GeoTIFF files.
It also creates a mask for the data based on a given polygon and plots the data if required.
"""

import os
import subprocess
import wradlib as wrl
import matplotlib.pyplot as plt
import matplotlib.path as mplp
import numpy as np
import numpy.ma as ma
import xarray as xr
import rasterio as rio
import calendar
from datetime import datetime
from pyproj import Transformer

import shutil
import urllib.request
from contextlib import closing


def get_radolan_coordinates(epsg='4326'):
    """
    Get the RADOLAN coordinates in EPSG:4326 or convert them to the specified EPSG code.
    :param epsg: The EPSG code for the coordinate reference system (default is '4326').
    :return: The X and Y coordinates (2d numpy arrays).
    """
    radolan_grid_xy = wrl.georef.get_radolan_grid(900,900, wgs84=True)
    xx = radolan_grid_xy[:,:,0]
    yy = radolan_grid_xy[:,:,1]

    if epsg != '4326':
        print(f'Converting RADOLAN coordinates from EPSG:4326 to EPSG:{epsg}.')
        transformer = Transformer.from_crs('epsg:4326', f'epsg:{epsg}')
        x, y = transformer.transform(yy, xx)
    else:
        print('Using RADOLAN coordinates in EPSG:4326 (y=lat, x=lon)')
        x = xx
        y = yy
    return x, y


def make_mask(line, X, Y):
    """
    Create a mask for the given line and coordinates.
    :param line: The line that defines the shape.
    :param X: The X coordinates (2d numpy array).
    :param Y: The Y coordinates (2d numpy array).
    :return: A mask (2d numpy array) TRUE inside the shape.
    """
    mpath = mplp.Path(line, closed=True)
    points = np.array((X.flatten(), Y.flatten())).T
    mask = mpath.contains_points(points).reshape(Y.shape)
    return mask


def get_data(url, year, month, tmppath='./tmp'):
    """
    Download and extract data from the given URL for the specified year and month.
    :param url: The URL to download the data from.
    :param year: The year of the data.
    :param month: The month of the data.
    :param tmppath: The temporary path to store the downloaded data.
    """
    filename = f'SF{year}{month:02}.tar.gz'
    
    # make tmp dir
    if os.path.isdir(tmppath) == False:
        os.makedirs(tmppath, exist_ok=True)
    
    # download data
    print(f'Downloading RADOLAN data from {url}/{year}/{filename} to {tmppath}.')
    with closing(urllib.request.urlopen(f'{url}/{year}/{filename}')) as r:
        with open(f'{tmppath}/{filename}', 'wb') as f:
            shutil.copyfileobj(r, f)
    
    # extract data
    print(f'Extracting {tmppath}/{filename} to {tmppath}.')
    cline = f'tar -xzvf {tmppath}/{filename} -C {tmppath}'
    print(cline)
    p = subprocess.run(str(cline), shell=True, check=True, capture_output=True, encoding='utf-8')
    if p.returncode != 0:
        print(f'Command {p.args} exited with {p.returncode} code, output: \n{p.stdout}')


def get_recent_data(url, year, month, timestep, tmppath='./tmp'):
    """
    Download and extract data from the given URL for the specified year and month.
    :param url: The URL to download the data from.
    :param month: The month of the data.
    :param timestep: daily or hourly
    :param tmppath: The temporary path to store the downloaded data.
    """

    days = calendar.monthrange(year, month)[1]  # get last day of month
    for day in np.arange(1, days+1):

        if timestep == 'daily':
            time = datetime(year=year, month=month, day=day, hour=23, minute=50).strftime("%y%m%d%H%M")
            displaytime = datetime(year=year, month=month, day=day).strftime("%Y-%m-%d")
    
            filename = f'raa01-sf_10000-{time}-dwd---bin.gz'
            
            # make tmp dir
            if os.path.isdir(tmppath) == False:
                os.makedirs(tmppath, exist_ok=True)
        
            # download data
            print(f'Downloading RADOLAN data from {url}/{filename} to {tmppath}.')
            with closing(urllib.request.urlopen(f'{url}/{filename}')) as r:
                with open(f'{tmppath}/{filename}', 'wb') as f:
                    shutil.copyfileobj(r, f)
        
            # extract data
            print(f'Extracting {tmppath}/{filename} to {tmppath}.')
            cline = f'gunzip {tmppath}/{filename}'
            print(cline)
            p = subprocess.run(str(cline), shell=True, check=True, capture_output=True, encoding='utf-8')
            if p.returncode != 0:
                print(f'Command {p.args} exited with {p.returncode} code, output: \n{p.stdout}')

        if timestep == 'hourly':
            for hour in range(24):
                time = datetime(year=year, month=month, day=day, hour=hour, minute=50).strftime("%y%m%d%H%M")
                displaytime = datetime(year=year, month=month, day=day, hour=hour, minute=50).strftime("%Y-%m-%d:%H%M")
        
                filename = f'raa01-rw_10000-{time}-dwd---bin.gz'
                
                # make tmp dir
                if os.path.isdir(tmppath) == False:
                    os.makedirs(tmppath, exist_ok=True)
            
                # download data
                print(f'Downloading RADOLAN data from {url}/{filename} to {tmppath}.')
                with closing(urllib.request.urlopen(f'{url}/{filename}')) as r:
                    with open(f'{tmppath}/{filename}', 'wb') as f:
                        shutil.copyfileobj(r, f)
            
                # extract data
                print(f'Extracting {tmppath}/{filename} to {tmppath}.')
                cline = f'gunzip {tmppath}/{filename}'
                print(cline)
                p = subprocess.run(str(cline), shell=True, check=True, capture_output=True, encoding='utf-8')
                if p.returncode != 0:
                    print(f'Command {p.args} exited with {p.returncode} code, output: \n{p.stdout}')


def plot_radolan(xclip, yclip, rwclip, displaytime, time):
    fig, ax = plt.subplots(1, 1, figsize=[5, 4])
    cax = ax.pcolormesh(xclip, yclip, rwclip)
    fig.colorbar(cax, label='Daily precipitation (mm)')
    ax.set_title(f'Ahr RADOLAN - {displaytime}')
    plt.savefig(f'./plots/Ahr-RADOLAN-{time}.png', dpi=300)
    plt.show()

    
def save_to_netcdf(xclip, yclip, rwclip, epsg, savepath, time):
    # save to netcdf
    indy = np.arange(0, xclip.shape[0])
    indx = np.arange(0, xclip.shape[1])
    raddata = xr.DataArray(rwclip, dims=['y', 'x'], coords={'y': indy, 'x': indx})
    xcoords = xr.DataArray(xclip, dims=['y', 'x'], coords={'y': indy, 'x': indx})
    ycoords = xr.DataArray(yclip, dims=['y', 'x'], coords={'y': indy, 'x': indx})
    
    xrw = xr.Dataset(dict(
        raddata = raddata,
        xcoords = xcoords,
        ycoords = ycoords,
        epsg = epsg
    ))
    xrw.to_netcdf(f'{savepath}/RADOLAN_{time}.nc')

def save_to_geotiff(xclip, yclip, rwclip, epsg, savepath, time):
    # save to tif
    height, width = rwclip.shape[0], rwclip.shape[1]
    dx = np.abs(xclip[0, 1] - xclip[0, 0])
    dy = np.abs(yclip[1, 0] - yclip[0, 0])
    ul = xclip[0, 0], yclip[0, 0]
        
    transform = rio.transform.from_origin(ul[0], ul[1], dx, dy)
    metadata = {
        'driver': 'GTiff',
        'dtype': 'float32',
        'count': 1,
        'height': height,
        'width': width,
        'transform': transform,
        'crs': f'EPSG:{epsg}'
    }
    
    with rio.open(f'{savepath}/RADOLAN_{time}.tif', 'w', **metadata) as dst:
        dst.write(rwclip, 1)

def data2raster(savepath, year, month, timestep, mask, X, Y, plot=False, fileformat='netcdf', tmppath='./tmp', epsg=4326):
    """
    Convert RADOLAN data to raster format and save it as a GeoTIFF file.
    :param savepath: The path to save the raster files.
    :param year: The year of the data.
    :param month: The month of the data.
    :param timestep: daily or hourly
    :param mask: The mask to apply to the data.
    :param X: The X coordinates (2d numpy array).
    :param Y: The Y coordinates (2d numpy array).
    :param plot: Whether to plot the data.
    :param fileformat: The format of the data (options are netcdf or geotif, default is 'netcdf').
    :param tmppath: The temporary path where the data is stored.
    :param epsg: The EPSG code for the coordinate reference system.
    """
    days = calendar.monthrange(year, month)[1]  # get last day of month

    print(f'Processing RADOLAN data in {tmppath}.')
    print(f'Output will be saved as {fileformat} in {savepath} with projection EPSG:{epsg}.')
    
    for day in np.arange(1, days+1):

        if timestep == 'daily':
            time = datetime(year=year, month=month, day=day, hour=23, minute=50).strftime("%y%m%d%H%M")
            displaytime = datetime(year=year, month=month, day=day).strftime("%Y-%m-%d")
    
            radfile = f'{tmppath}/raa01-sf_10000-{time}-dwd---bin'
    
            if not os.path.isfile(radfile):
                print(f'File {radfile} does not exist. Skipping.')
                with open(f'{savepath}/missing_files.txt', 'a') as f:
                    f.write(f'{radfile}\n')
                continue
    
            rwdata, rwattrs = wrl.io.read_radolan_composite(radfile)
            
            # do some masking
            sec = rwattrs['secondary']
            rwdata.flat[sec] = -9999
            mrwdata = ma.array(rwdata, mask=~mask)
        
            padding = 1e4
            imin = np.where(X[0, :] > np.min(X[mask]) - padding)[0][0]
            imax = np.where(X[0, :] < np.max(X[mask]) + padding)[0][-1]
            jmin = np.where(Y[:, 0] > np.min(Y[mask]) - padding)[0][0]
            jmax = np.where(Y[:, 0] < np.max(Y[mask]) + padding)[0][-1]
        
            xclip = X[jmin:jmax, imin:imax].copy()
            yclip = Y[jmin:jmax, imin:imax].copy()
            rwclip = mrwdata[jmin:jmax, imin:imax].copy()
        
            if plot == True and (rwclip > 1e-3 ).any():
                if os.path.isdir('./plots/') == False:
                    os.makedirs('./plots/', exist_ok=True)
                plot_radolan(xclip, yclip, rwclip, displaytime, time)
                    
            if os.path.isdir(savepath) == False:
                os.makedirs(savepath, exist_ok=True)
    
            if fileformat == 'netcdf':
                save_to_netcdf(xclip, yclip, rwclip, epsg, savepath, time)
    
            elif fileformat == 'geotif':
                save_to_geotiff(xclip, yclip, rwclip, epsg, savepath, time)

        if timestep == 'hourly':
            for hour in range(24):
                time = datetime(year=year, month=month, day=day, hour=hour, minute=50).strftime("%y%m%d%H%M")
                displaytime = datetime(year=year, month=month, day=day, hour=hour, minute=50).strftime("%Y-%m-%d:%H%M")
    
                radfile = f'{tmppath}/raa01-rw_10000-{time}-dwd---bin'
        
                if not os.path.isfile(radfile):
                    print(f'File {radfile} does not exist. Skipping.')
                    with open(f'{savepath}/missing_files.txt', 'a') as f:
                        f.write(f'{radfile}\n')
                    continue
        
                rwdata, rwattrs = wrl.io.read_radolan_composite(radfile)
                
                # do some masking
                sec = rwattrs['secondary']
                rwdata.flat[sec] = -9999
                mrwdata = ma.array(rwdata, mask=~mask)
            
                padding = 1e4
                imin = np.where(X[0, :] > np.min(X[mask]) - padding)[0][0]
                imax = np.where(X[0, :] < np.max(X[mask]) + padding)[0][-1]
                jmin = np.where(Y[:, 0] > np.min(Y[mask]) - padding)[0][0]
                jmax = np.where(Y[:, 0] < np.max(Y[mask]) + padding)[0][-1]
            
                xclip = X[jmin:jmax, imin:imax].copy()
                yclip = Y[jmin:jmax, imin:imax].copy()
                rwclip = mrwdata[jmin:jmax, imin:imax].copy()
            
                if plot == True and (rwclip > 1e-3 ).any():
                    if os.path.isdir('./plots/') == False:
                        os.makedirs('./plots/', exist_ok=True)
                    plot_radolan(xclip, yclip, rwclip, displaytime, time)
                        
                if os.path.isdir(savepath) == False:
                    os.makedirs(savepath, exist_ok=True)
        
                if fileformat == 'netcdf':
                    save_to_netcdf(xclip, yclip, rwclip, epsg, savepath, time)
        
                elif fileformat == 'geotif':
                    save_to_geotiff(xclip, yclip, rwclip, epsg, savepath, time)
                

def clean_up(tmppath='./tmp'):
    """
    Clean up by removing the temporary directory.
    :param tmppath: The temporary path to clean up.
    """
    print(f'Cleaning up: removing tree {tmppath}.')
    shutil.rmtree(tmppath)

if __name__ == "__main__":
    print("This module is not intended to be run directly.")
    print("Please use it as a library in your own scripts.")
    print("For example: from pyradolan.pyradolan import get_radolan_coordinates, get_data, make_mask, data2raster, clean_up")
