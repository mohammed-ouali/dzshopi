from httpx import AsyncClient


async def test_get_and_update_my_profile(client: AsyncClient, make_user, auth_headers):
    user = await make_user(email="me@example.com", first_name="Old", last_name="Name")

    get_resp = await client.get("/api/users/profile", headers=auth_headers(user))
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "me@example.com"
    assert get_resp.json()["first_name"] == "Old"

    patch_resp = await client.patch(
        "/api/users/profile",
        headers=auth_headers(user),
        json={"first_name": "Updated"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["first_name"] == "Updated"
    assert patch_resp.json()["last_name"] == "Name"


async def test_change_password_success_and_wrong_current(
    client: AsyncClient,
    make_user,
    auth_headers,
):
    user = await make_user(email="pw@example.com", password="InitialPassword1!")

    wrong = await client.patch(
        "/api/users/me/password",
        headers=auth_headers(user),
        json={"current_password": "WrongPassword!", "new_password": "NewPassword2!"},
    )
    assert wrong.status_code == 401

    ok = await client.patch(
        "/api/users/me/password",
        headers=auth_headers(user),
        json={"current_password": "InitialPassword1!", "new_password": "NewPassword2!"},
    )
    assert ok.status_code == 204

    login = await client.post(
        "/api/auth/login",
        json={"email": "pw@example.com", "password": "NewPassword2!"},
    )
    assert login.status_code == 200


async def test_deactivate_my_profile_blocks_subsequent_access(
    client: AsyncClient,
    make_user,
    auth_headers,
):
    user = await make_user(email="bye@example.com")
    headers = auth_headers(user)

    deact = await client.post("/api/users/profile/deactivate", headers=headers)
    assert deact.status_code == 204

    after = await client.get("/api/users/profile", headers=headers)
    assert after.status_code == 401


async def test_admin_user_operations_and_rbac(client: AsyncClient, make_user, auth_headers):
    admin = await make_user(email="admin@example.com", is_admin=True)
    regular = await make_user(email="reg@example.com", first_name="Reg", last_name="One")

    # Regular user forbidden from admin endpoints
    assert (await client.get("/api/users", headers=auth_headers(regular))).status_code == 403
    assert (
        await client.get(f"/api/users/{regular.id}", headers=auth_headers(regular))
    ).status_code == 403
    assert (
        await client.post(f"/api/users/{regular.id}/deactivate", headers=auth_headers(regular))
    ).status_code == 403
    assert (
        await client.post(f"/api/users/{regular.id}/activate", headers=auth_headers(regular))
    ).status_code == 403

    # Admin can list and filter users
    listing = await client.get("/api/users?q=reg", headers=auth_headers(admin))
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["email"] == "reg@example.com"

    # Admin can deactivate and reactivate
    deact = await client.post(f"/api/users/{regular.id}/deactivate", headers=auth_headers(admin))
    assert deact.status_code == 204

    hidden = await client.get(f"/api/users/{regular.id}", headers=auth_headers(admin))
    assert hidden.status_code == 404

    act = await client.post(f"/api/users/{regular.id}/activate", headers=auth_headers(admin))
    assert act.status_code == 204

    visible = await client.get(f"/api/users/{regular.id}", headers=auth_headers(admin))
    assert visible.status_code == 200
    assert visible.json()["is_active"] is True
