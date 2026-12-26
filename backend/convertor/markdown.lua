-- Curăță documentul înainte de conversie: fără cod HTML activ și fără descărcări de pe internet.

local function is_remote(address)
  return address:match("^%a[%w+.-]+:") or address:match("^[/\\][/\\]")
end

function RawInline(raw)
  if raw.format:match("^html") and raw.text:lower():match("^<br%s*/?>$") then
    return pandoc.LineBreak()
  end
  return {}
end

function RawBlock()
  return {}
end

local PICTURES = { png = true, jpg = true, jpeg = true, gif = true, bmp = true, svg = true, webp = true, tif = true, tiff = true }

function Image(image)
  if image.src:match("^data:image/") then
    return nil
  end
  local path = image.src:gsub("%%(%x%x)", function(hex)
    return string.char(tonumber(hex, 16))
  end)
  if is_remote(path) then
    -- Imaginea de pe internet devine link.
    local text = #image.caption > 0 and image.caption or { pandoc.Str(image.src) }
    if image.src:match("^https?:") then
      return pandoc.Link(text, image.src)
    end
    return text
  end
  -- Altfel, orice fișier de pe calculator ar putea ajunge în documentul rezultat.
  -- Pandoc ignoră ce urmează după # sau ?, deci "secret.txt#.png" nu este o poză.
  local extension = path:match("%.(%w+)$")
  if path:find("[?#]") or not (extension and PICTURES[extension:lower()]) then
    return image.caption
  end
end

function Link(link)
  local scheme = link.target:gsub("[%s%c]", ""):match("^(%a[%w+.-]*):")
  if scheme and not ({ http = true, https = true, mailto = true })[scheme:lower()] then
    return link.content
  end
end

-- Restul câmpurilor din antet pot încărca stiluri sau scripturi.
local METADATA = { title = true, subtitle = true, author = true, date = true, lang = true }

function Meta(meta)
  for name in pairs(meta) do
    if not METADATA[name] then
      meta[name] = nil
    end
  end
  return meta
end
