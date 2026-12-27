import test from "node:test";
import assert from "node:assert/strict";
import {roles,roleLabels,allowedRoles} from "../src/lib/roles.ts";

const session=(values={})=>({user_id:"fixture",admin:false,csrf_token:"fixture",kbs:[],...values});

test("The account menu has the five agreed business roles",()=>{
 assert.deepEqual(roles.map(r=>roleLabels[r]),["Quản trị vận hành","Quản trị IT doanh nghiệp","Khách hàng","Nhân viên","Chưa cấp quyền"]);
});
test("The existing access capability maps to enterprise IT without a separate role",()=>{
 const allowed=allowedRoles(session({can_manage_access:true}));
 assert.ok(allowed.includes("IT"));
 assert.ok(!allowed.includes("Admin"));
 assert.ok(!allowed.includes("Không quyền"));
});
test("Operations, employees and unassigned accounts do not gain IT permissions",()=>{
 assert.deepEqual(allowedRoles(session({admin:true})),["Admin","Khách hàng"]);
 assert.deepEqual(allowedRoles(session({kbs:[{kb_id:"k01",can_read:true,can_manage:false}]})),["Khách hàng","Nhân viên"]);
 assert.deepEqual(allowedRoles(session()),["Khách hàng","Không quyền"]);
});
