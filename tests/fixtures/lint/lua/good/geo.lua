-- Sample module that follows COMMENTING.md: ground geometry helpers.

local M = {}

--- Returns the camera-to-ground distance along the optical axis.
---@param height_m number Camera height above the ground, in meters.
---@param pitch_rad number Downward pitch from horizontal, in radians.
---@return number range_m Slant range in meters.
function M.slant_range(height_m, pitch_rad)
  return height_m / math.sin(pitch_rad)
end

--- Limits a distance to zero or more.
---@param x number Distance in meters.
---@return number clamped The distance, or 0 if it was negative.
local function clamp(x)
  return math.max(0, x)
end

--- Scales a distance after limiting it to zero or more.
---@param x number Distance in meters.
---@param k number Scale factor, unitless.
---@return number scaled The scaled distance in meters.
local function scale(x, k)
  return clamp(x) * k
end

return { geo = M, scale = scale }
