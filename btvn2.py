
from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, EmailStr,Field 

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]



class CreateAsset(BaseModel):
    serial_number: str
    model: str
    stock_available: int = Field(ge=0)
    status: str


class CreateAllocation(BaseModel):
    asset_id: int
    employee_email: EmailStr
    allocated_quantity: int
    start_date: str
    duration_months: int



@app.post('/assets', status_code=status.HTTP_201_CREATED)
def add_asset(asset: CreateAsset):
    existing = next((a for a in assets if a['serial_number'] == asset.serial_number), None)
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Số serial đã tồn tại")

    if not (2 <= len(asset.model.strip()) <= 255):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Model phải từ 2 đến 255 ký tự")

    if asset.status.upper() not in ['READY', 'ALLOCATED', 'REPAIRING', 'SCRAPPED']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Trạng thái không hợp lệ")

    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status.upper()
    }
    assets.append(new_asset)
    return new_asset


@app.get('/assets')
def get_assets(keyword: str = None, status_filter: str = None, min_stock: int = None):
    result = assets

    if keyword:
        result = [a for a in result if keyword.lower() in a['serial_number'].lower() or keyword.lower() in a['model'].lower()]

    if status_filter:
        result = [a for a in result if a['status'] == status_filter.upper()]

    if min_stock is not None:
        result = [a for a in result if a['stock_available'] >= min_stock]

    return result


@app.get('/assets/{asset_id}')
def get_asset_by_id(asset_id: int):
    found = next((a for a in assets if a['id'] == asset_id), None)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return {'message': 'Tìm thấy thiết bị', 'data': found}


@app.put('/assets/{asset_id}')
def update_asset(asset_id: int, asset: CreateAsset):
    found = next((a for a in assets if a['id'] == asset_id), None)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

    duplicate = next((a for a in assets if a['id'] != asset_id and a['serial_number'] == asset.serial_number), None)
    if duplicate:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Số serial đã tồn tại")

    if not (2 <= len(asset.model.strip()) <= 255):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Model phải từ 2 đến 255 ký tự")

    if asset.status.upper() not in ['READY', 'ALLOCATED', 'REPAIRING', 'SCRAPPED']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Trạng thái không hợp lệ")

    found['serial_number'] = asset.serial_number
    found['model'] = asset.model
    found['stock_available'] = asset.stock_available
    found['status'] = asset.status.upper()

    return {'message': 'Cập nhật thành công', 'data': found}


@app.delete('/assets/{asset_id}')
def delete_asset(asset_id: int):
    found = next((a for a in assets if a['id'] == asset_id), None)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    assets.remove(found)
    return {'message': 'Xóa thành công'}



@app.post('/allocations', status_code=status.HTTP_201_CREATED)
def add_allocation(allocation: CreateAllocation):
    asset = next((a for a in assets if a['id'] == allocation.asset_id), None)
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

    if asset['status'] != 'READY':
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Thiết bị hiện không sẵn sàng để cấp phát")

    if allocation.allocated_quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Số lượng cấp phát phải lớn hơn 0")

    if allocation.allocated_quantity > asset['stock_available']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Số lượng vượt quá tồn kho khả dụng")

    if not (1 <= allocation.duration_months <= 12):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Thời gian mượn phải từ 1 đến 12 tháng")

    new_allocation = {
        "id": len(allocations) + 1,
        "asset_id": allocation.asset_id,
        "employee_email": allocation.employee_email,
        "allocated_quantity": allocation.allocated_quantity,
        "start_date": allocation.start_date,
        "duration_months": allocation.duration_months
    }
    allocations.append(new_allocation)
    asset['stock_available'] -= allocation.allocated_quantity

    return new_allocation


@app.get('/allocations')
def get_allocations():
    return allocations