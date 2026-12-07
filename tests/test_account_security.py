import asyncio
import re
import uuid
from urllib.parse import unquote
import httpx
import helpu
from helpu import app

async def req(method,path,**kwargs):
    transport=httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport,base_url="http://test") as client:
        return await client.request(method,path,**kwargs)

def test_refresh_token_rotation_and_logout():
    email="refresh-"+uuid.uuid4().hex+"@example.com"
    created=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Refresh QA","password":"correct-horse-battery"}))
    assert created.status_code==201
    old=created.json()["refresh_token"]
    renewed=asyncio.run(req("POST","/api/v1/auth/refresh",json={"refresh_token":old}))
    assert renewed.status_code==200
    new=renewed.json()["refresh_token"]
    assert new!=old
    replay=asyncio.run(req("POST","/api/v1/auth/refresh",json={"refresh_token":old}))
    assert replay.status_code==401
    signed_out=asyncio.run(req("POST","/api/v1/auth/logout",json={"refresh_token":new}))
    assert signed_out.status_code==200
    assert asyncio.run(req("POST","/api/v1/auth/refresh",json={"refresh_token":new})).status_code==401

def test_password_reset_email_and_token(monkeypatch):
    sent=[]
    async def fake_send(to,subject,html):
        sent.append((to,subject,html)); return True
    monkeypatch.setattr(helpu,"send_email",fake_send)
    email="reset-"+uuid.uuid4().hex+"@example.com"
    reg=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Reset QA","password":"correct-horse-battery"}))
    assert reg.status_code==201
    requested=asyncio.run(req("POST","/api/v1/auth/request-password-reset",json={"email":email}))
    assert requested.status_code==200 and sent
    raw=re.search(r"token=([^&\"]+)",sent[-1][2]).group(1)
    reset=asyncio.run(req("POST","/api/v1/auth/reset-password",json={"email":email,"token":raw,"new_password":"new-correct-password"}))
    assert reset.status_code==200
    login=asyncio.run(req("POST","/api/v1/auth/login",json={"email":email,"password":"new-correct-password"}))
    assert login.status_code==200

def test_email_verification_can_be_enforced(monkeypatch):
    sent=[]
    async def fake_send(to,subject,html):
        sent.append((to,subject,html)); return True
    monkeypatch.setattr(helpu,"send_email",fake_send)
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION","false")
    email="verify-"+uuid.uuid4().hex+"@example.com"
    reg=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Verify QA","password":"correct-horse-battery"}))
    assert reg.status_code==201
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION","true")
    token=reg.json()["access_token"]
    blocked=asyncio.run(req("GET","/api/v1/auth/me",headers={"Authorization":"Bearer "+token}))
    assert blocked.status_code==403
    requested=asyncio.run(req("POST","/api/v1/auth/request-verification",json={"email":email}))
    assert requested.status_code==200 and sent
    raw=re.search(r"token=([^&\"]+)",sent[-1][2]).group(1)
    verified=asyncio.run(req("GET","/api/v1/auth/verify-email",params={"email":email,"token":raw}))
    assert verified.status_code==200
    allowed=asyncio.run(req("GET","/api/v1/auth/me",headers={"Authorization":"Bearer "+token}))
    assert allowed.status_code==200

def test_account_deletion_requires_password_and_removes_account():
    email="delete-"+uuid.uuid4().hex+"@example.com"
    reg=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Delete QA","password":"correct-horse-battery"}))
    headers={"Authorization":"Bearer "+reg.json()["access_token"]}
    bad=asyncio.run(req("DELETE","/api/v1/auth/me",headers=headers,json={"password":"wrong-password"}))
    assert bad.status_code==401
    good=asyncio.run(req("DELETE","/api/v1/auth/me",headers=headers,json={"password":"correct-horse-battery"}))
    assert good.status_code==204
    assert asyncio.run(req("GET","/api/v1/auth/me",headers=headers)).status_code==401


def test_profile_update_and_password_change_revoke_refresh_tokens():
    email="profile-"+uuid.uuid4().hex+"@example.com"
    created=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Before Name","password":"correct-horse-battery"}))
    pair=created.json()
    headers={"Authorization":"Bearer "+pair["access_token"]}
    changed=asyncio.run(req("PATCH","/api/v1/auth/me",headers=headers,json={"full_name":"After Name"}))
    assert changed.status_code==200 and changed.json()["user"]["full_name"]=="After Name"
    password=asyncio.run(req("POST","/api/v1/auth/change-password",headers=headers,json={"current_password":"correct-horse-battery","new_password":"new-correct-password"}))
    assert password.status_code==200
    assert asyncio.run(req("GET","/api/v1/auth/me",headers=headers)).status_code==401
    assert asyncio.run(req("POST","/api/v1/auth/refresh",json={"refresh_token":pair["refresh_token"]})).status_code==401
    assert asyncio.run(req("POST","/api/v1/auth/login",json={"email":email,"password":"new-correct-password"})).status_code==200
