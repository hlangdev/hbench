# frozen_string_literal: true

class JsonParser
  attr_reader :obj_count, :str_bytes, :int_sum, :dec_sum, :true_count

  def initialize(buf)
    @buf = buf
    @len = buf.bytesize
    @pos = 0
    @obj_count = 0
    @str_bytes = 0
    @int_sum = 0
    @dec_sum = 0
    @true_count = 0
  end

  def skip_ws
    buf = @buf
    len = @len
    pos = @pos
    while pos < len
      c = buf.getbyte(pos)
      if c == 32 || c == 10 || c == 13 || c == 9
        pos += 1
      else
        break
      end
    end
    @pos = pos
  end

  def parse_string
    buf = @buf
    len = @len
    pos = @pos + 1
    sb = @str_bytes
    while pos < len
      c = buf.getbyte(pos)
      pos += 1
      if c == 34
        @pos = pos
        @str_bytes = sb
        return
      end
      if c == 92 && pos < len
        pos += 1
        sb += 1
      else
        sb += 1
      end
    end
    @pos = pos
    @str_bytes = sb
  end

  def parse_number
    buf = @buf
    len = @len
    pos = @pos
    sign = 1
    if pos < len && buf.getbyte(pos) == 45
      sign = -1
      pos += 1
    end
    iv = 0
    while pos < len
      c = buf.getbyte(pos)
      if c >= 48 && c <= 57
        iv = iv * 10 + (c - 48)
        pos += 1
      else
        break
      end
    end
    if pos < len && buf.getbyte(pos) == 46
      pos += 1
      frac = 0
      digits = 0
      while pos < len
        c = buf.getbyte(pos)
        if c >= 48 && c <= 57
          if digits < 2
            frac = frac * 10 + (c - 48)
            digits += 1
          end
          pos += 1
        else
          break
        end
      end
      while digits < 2
        frac *= 10
        digits += 1
      end
      @dec_sum += sign * (iv * 100 + frac)
    else
      @int_sum += sign * iv
    end
    @pos = pos
  end

  def parse_object
    @obj_count += 1
    @pos += 1
    skip_ws
    if @pos < @len && @buf.getbyte(@pos) == 125
      @pos += 1
      return
    end
    while @pos < @len
      skip_ws
      parse_string
      skip_ws
      if @pos < @len && @buf.getbyte(@pos) == 58
        @pos += 1
      end
      parse_value
      skip_ws
      if @pos < @len && @buf.getbyte(@pos) == 44
        @pos += 1
      elsif @pos < @len && @buf.getbyte(@pos) == 125
        @pos += 1
        return
      else
        return
      end
    end
  end

  def parse_array
    @pos += 1
    skip_ws
    if @pos < @len && @buf.getbyte(@pos) == 93
      @pos += 1
      return
    end
    while @pos < @len
      parse_value
      skip_ws
      if @pos < @len && @buf.getbyte(@pos) == 44
        @pos += 1
      elsif @pos < @len && @buf.getbyte(@pos) == 93
        @pos += 1
        return
      else
        return
      end
    end
  end

  def parse_value
    skip_ws
    return if @pos >= @len
    c = @buf.getbyte(@pos)
    if c == 123
      parse_object
    elsif c == 91
      parse_array
    elsif c == 34
      parse_string
    elsif c == 116
      @true_count += 1
      @pos += 4
    elsif c == 102
      @pos += 5
    elsif c == 110
      @pos += 4
    else
      parse_number
    end
  end
end

count = 100_000
buf = String.new(capacity: count * 128 + 64, encoding: Encoding::BINARY)
buf << "["
i = 0
while i < count
  buf << "," if i > 0
  buf << '{"id":' << i.to_s
  buf << (i % 3 != 0 ? ',"active":true,"score":' : ',"active":false,"score":')
  buf << ((i * 17) % 1000).to_s << "."
  frac = (i * 31) % 100
  buf << "0" if frac < 10
  buf << frac.to_s
  buf << ((i & 1) == 0 ? ',"tags":["alpha",' : ',"tags":["gamma",')
  buf << ((i & 2) == 0 ? '"beta"],"meta":{"x":' : '"delta"],"meta":{"x":')
  buf << ((i * 13) % 500).to_s << ',"y":' << (-((i * 7) % 500)).to_s << "}}"
  i += 1
end
buf << "]"

parser = JsonParser.new(buf)
parser.parse_value
puts "RESULT=#{parser.obj_count}:#{parser.str_bytes}:#{parser.int_sum}:#{parser.dec_sum}:#{parser.true_count}"
