-- KEYS[1]: RPM bucket key, KEYS[2]: TPM bucket key
-- (in Redis Cluster both keys must hash to one slot: put the user ID in a hash tag,
--  for example rpm:{u42} and tpm:{u42})
-- ARGV[1]: Max RPM, ARGV[2]: RPM refill rate/sec
-- ARGV[3]: Max TPM, ARGV[4]: TPM refill rate/sec
-- ARGV[5]: Estimated tokens, ARGV[6]: Current timestamp

local rpm_key = KEYS[1]
local tpm_key = KEYS[2]
local max_rpm = tonumber(ARGV[1])
local rpm_refill = tonumber(ARGV[2])
local max_tpm = tonumber(ARGV[3])
local tpm_refill = tonumber(ARGV[4])
local tokens_needed = tonumber(ARGV[5])
local now = tonumber(ARGV[6])

-- 1. Refresh RPM Bucket
local rpm_data = redis.call("HMGET", rpm_key, "tokens", "last_update")
local curr_rpm = tonumber(rpm_data[1]) or max_rpm
local last_rpm_update = tonumber(rpm_data[2]) or now
local rpm_delta = math.max(0, (now - last_rpm_update) * rpm_refill)
curr_rpm = math.min(max_rpm, curr_rpm + rpm_delta)

-- 2. Refresh TPM Bucket
local tpm_data = redis.call("HMGET", tpm_key, "tokens", "last_update")
local curr_tpm = tonumber(tpm_data[1]) or max_tpm
local last_tpm_update = tonumber(tpm_data[2]) or now
local tpm_delta = math.max(0, (now - last_tpm_update) * tpm_refill)
curr_tpm = math.min(max_tpm, curr_tpm + tpm_delta)

-- 3. Check Capacity
if curr_rpm >= 1 and curr_tpm >= tokens_needed then
    curr_rpm = curr_rpm - 1
    curr_tpm = curr_tpm - tokens_needed
    -- Never move last_update back: a second node with a slower clock would add free tokens
    redis.call("HMSET", rpm_key, "tokens", curr_rpm, "last_update", math.max(now, last_rpm_update))
    redis.call("HMSET", tpm_key, "tokens", curr_tpm, "last_update", math.max(now, last_tpm_update))
    redis.call("EXPIRE", rpm_key, 120)
    redis.call("EXPIRE", tpm_key, 120)
    return {1, curr_rpm, curr_tpm} -- Allowed
else
    return {0, curr_rpm, curr_tpm} -- Rejected / Must Buffer
end
