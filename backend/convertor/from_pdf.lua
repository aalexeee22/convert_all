-- Reface structura unui document obținut din PDF: liste și tabele simple.

local BULLETS = "•◦▪●○■□➢✓❖◻‣⁃-"
local TEXT_ONLY = FORMAT:match("plain") or FORMAT:match("gfm") or FORMAT:match("commonmark")

local function is_space(inline)
  return inline.t == "Space" or inline.t == "SoftBreak"
end

-- Felul listei și numărul, dacă rândul începe cu un marcaj urmat de spațiu.
local function marker(line)
  local first, second = line[1], line[2]
  if not (first and first.t == "Str" and second and is_space(second)) then
    return nil
  end
  if pandoc.text.len(first.text) == 1 and BULLETS:find(first.text, 1, true) then
    return "bullet"
  end
  local number = first.text:match("^(%d%d?%d?)[.)]$")
  if number then
    return "number", tonumber(number)
  end
end

local function trim(line)
  while line[1] and is_space(line[1]) do
    line:remove(1)
  end
  while line[#line] and is_space(line[#line]) do
    line:remove(#line)
  end
  return line
end

local function lines_of(inlines)
  local lines = { pandoc.Inlines({}) }
  for _, inline in ipairs(inlines) do
    if inline.t == "LineBreak" then
      table.insert(lines, pandoc.Inlines({}))
    else
      lines[#lines]:insert(inline)
    end
  end
  return lines
end

local function split_lists(para)
  local blocks = pandoc.Blocks({})
  local text = pandoc.Inlines({})
  local item = nil

  local function flush()
    if #text > 0 then
      blocks:insert(pandoc.Para(text))
      text = pandoc.Inlines({})
    end
  end

  for _, line in ipairs(lines_of(para.content)) do
    trim(line)
    local kind, number = marker(line)
    if kind then
      flush()
      line:remove(1)
      item = pandoc.Plain(trim(line))
      if kind == "bullet" then
        blocks:insert(pandoc.BulletList({ { item } }))
      else
        blocks:insert(pandoc.OrderedList({ { item } }, pandoc.ListAttributes(number)))
      end
    elseif item then
      -- Continuarea unui punct care nu a încăput pe un rând.
      local content = blocks[#blocks].content
      content[#content][1].content:insert(pandoc.Space())
      content[#content][1].content:extend(line)
    else
      if #text > 0 then
        text:insert(pandoc.LineBreak())
      end
      text:extend(line)
    end
  end
  flush()
  return item and blocks or nil
end

local function merge_lists(blocks)
  local result = pandoc.Blocks({})
  for _, block in ipairs(blocks) do
    local last = result[#result]
    if last and last.t == block.t and (block.t == "BulletList"
        or (block.t == "OrderedList" and block.start == last.start + #last.content)) then
      last.content:extend(block.content)
    else
      result:insert(block)
    end
  end
  return result
end

-- Indentarea din pagină nu înseamnă citat.
local function unquote(quote)
  return quote.content
end

local function clean_link(link)
  link.content = link.content:walk({ Underline = function(line) return line.content end })
  return link
end

local function clean_header(header)
  header.content = trim(header.content:walk({
    Strong = function(strong) return strong.content end,
    LineBreak = function() return pandoc.Space() end,
  }))
  return header
end

-- Celulele cu un singur paragraf permit un tabel simplu.
local function clean_table(grid)
  if TEXT_ONLY then
    for _, column in ipairs(grid.colspecs) do
      column[2] = nil
    end
  end
  return grid:walk({
    Cell = function(cell)
      if #cell.contents == 1 and cell.contents[1].t == "Para" then
        cell.contents = { pandoc.Plain(cell.contents[1].content) }
      end
      return cell
    end,
  })
end

local filters = {
  { BlockQuote = unquote },
  { Para = split_lists },
  { Blocks = merge_lists, Link = clean_link, Header = clean_header, Table = clean_table },
}
if TEXT_ONLY then
  table.insert(filters, {
    Para = function(para) if #trim(para.content) == 0 then return {} end end,
  })
end
if FORMAT:match("plain") then
  table.insert(filters, { Emph = function(emph) return emph.content end })
end
return filters
