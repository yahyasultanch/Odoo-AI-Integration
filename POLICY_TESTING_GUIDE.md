# Policy & Guardrails Engine - Testing Guide

## ✅ What's Been Implemented

The **Policy & Guardrails Engine** now validates ALL write operations before execution:

### **1. Spend Caps**
- Maximum order amount per transaction
- Daily spending limits per user
- Monthly spending limits per user
- Per-user and per-customer restrictions

### **2. Fiscal Position Validation**
- Proper fiscal position assignment based on country
- VAT number validation for intra-EU customers
- Country-specific tax rules
- EU compliance checking

### **3. User Permission Validation**
- Role-based access control
- User-specific order amount limits
- Settings group membership requirements

### **4. Approval Workflows**
- Automatic flagging of orders exceeding thresholds
- Approval notes added to orders
- Configurable approval groups

---

## 🧪 Testing Steps

### **Step 1: Upgrade the Module**

1. Go to Odoo: http://localhost:8069
2. Apps → Search "AI Natural Language Query Interface"
3. Click **"Upgrade"** button
4. Wait for completion

### **Step 2: Access Policy Management**

1. Go to **Settings → AI Assistant → Policies & Guardrails**
2. You should see an empty list (no policies yet)

### **Step 3: Create Test Policies**

#### **Policy 1: Maximum Order Amount (€5,000)**

Click **"New"** and create:
- **Name:** Max Order 5000
- **Policy Type:** Spend Cap
- **Max Order Amount:** 5000
- **Active:** Yes
- Click **Save**

#### **Policy 2: Require Approval Above €3,000**

Click **"New"** and create:
- **Name:** Approval Required Above 3000
- **Policy Type:** Approval Required
- **Require Approval Above:** 3000
- **Active:** Yes
- Click **Save**

#### **Policy 3: Fiscal Position Validation**

Click **"New"** and create:
- **Name:** Fiscal Position Enforcement
- **Policy Type:** Fiscal Position
- **Enforce Fiscal Position:** Yes
- **Validate VAT Number:** Yes
- **Active:** Yes
- Click **Save**

### **Step 4: Test with AI Assistant**

#### **Test 1: Normal Order (Should Pass)**
```
Create sales order for John Smith with 2x Cabinet with Doors
```
Expected: ✅ Success (under €5,000)

#### **Test 2: Large Order (Should Fail)**
```
Create sales order for John Smith with 50x Four Person Desk
```
Expected: ❌ Error: "Order amount €117,500.00 exceeds maximum allowed €5,000.00"

#### **Test 3: Medium Order (Requires Approval)**
```
Create sales order for John Smith with 15x Cabinet with Doors
```
Expected: ✅ Success but with note "REQUIRES APPROVAL"

### **Step 5: Test with Order Booker Agent**

Run the test:
```bash
python src/agents/order_booker_agent.py
```

You should see in the output:
```
🛡️  Validating against policies...
⚠️  Warning: Order amount €X requires approval (threshold: €3,000.00)
```

The order will be created with approval note in the Notes field.

### **Step 6: Test Email Processing**

Send an email to yahyaodoo1@gmail.com:
```
Subject: Large Order Request

Hello,

I need:
- 30x Four Person Desk

Best regards,
Test Customer
test@example.com
```

Run processor:
```bash
python src/services/order_email_processor.py
```

Expected: ❌ Order rejected due to policy violation (€70,500 > €5,000 limit)

---

## 📊 Policy Configuration Options

### **Spend Cap Policies:**
- `max_order_amount`: Single order limit
- `max_daily_amount`: Daily total limit per user
- `max_monthly_amount`: Monthly total limit per user
- `apply_to_user_ids`: Specific users (empty = all)
- `apply_to_partner_ids`: Specific customers (empty = all)

### **Approval Policies:**
- `require_approval_above`: Threshold amount
- `approval_group_id`: Who can approve

### **Fiscal Position Policies:**
- `enforce_fiscal_position`: Ensure fiscal position assigned
- `validate_vat_number`: Check VAT for intra-EU

### **User Permission Policies:**
- `max_order_amount`: Per-user order limit
- `apply_to_user_ids`: Restricted users

---

## 🔍 Validation Flow

```
Order Request
     ↓
AI Extraction
     ↓
Product Lookup
     ↓
🛡️ POLICY VALIDATION ← NEW!
     ├─ Spend Caps Check
     ├─ User Permissions Check
     ├─ Fiscal Position Check
     └─ Approval Requirements
     ↓
✅ Valid → Create Order
❌ Invalid → Reject with Error
⚠️  Requires Approval → Flag Order
```

---

## 🎯 Expected Results

### **Without Policies:**
- All orders created regardless of amount
- No approval tracking
- Basic tax only (Belgium 21%, others 0%)

### **With Policies:**
- ✅ Orders validated before creation
- ✅ Rejected if exceeds limits
- ✅ Flagged for approval if needed
- ✅ VAT warnings for EU customers
- ✅ User permission enforcement
- ✅ Daily/monthly tracking

---

## 🚀 Next Steps

After testing, you can:

1. **Adjust Policy Thresholds** - Change amounts as needed
2. **Add User-Specific Policies** - Restrict certain users
3. **Configure Approval Groups** - Set who can approve
4. **Enable/Disable Policies** - Toggle policies on/off
5. **Monitor Query History** - See policy violations in logs

---

## ❓ Troubleshooting

**Module won't upgrade:**
- Go to Settings → Activate Developer Mode
- Apps → Update Apps List
- Try upgrade again

**Policies not enforcing:**
- Check "Active" field is enabled
- Verify policy type matches your test
- Check if user/customer restrictions apply

**Validation errors:**
- Check Odoo logs: `docker logs odoo_web`
- Look for policy validation messages
- Verify policy configuration is correct

