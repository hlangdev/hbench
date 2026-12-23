#include <charconv>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <string>
#include <string_view>

namespace {

class Parser {
public:
    explicit Parser(std::string_view input) : buf_(input) {}

    void parse_value() {
        skip_ws();
        if (pos_ >= buf_.size()) return;
        const char c = buf_[pos_];
        if (c == '{') {
            parse_object();
        } else if (c == '[') {
            parse_array();
        } else if (c == '"') {
            parse_string();
        } else if (c == 't') {
            ++true_count_;
            pos_ += 4;
        } else if (c == 'f') {
            pos_ += 5;
        } else if (c == 'n') {
            pos_ += 4;
        } else {
            parse_number();
        }
    }

    std::int64_t obj_count() const noexcept { return obj_count_; }
    std::int64_t str_bytes() const noexcept { return str_bytes_; }
    std::int64_t int_sum() const noexcept { return int_sum_; }
    std::int64_t dec_sum() const noexcept { return dec_sum_; }
    std::int64_t true_count() const noexcept { return true_count_; }

private:
    void skip_ws() {
        while (pos_ < buf_.size()) {
            const char c = buf_[pos_];
            if (c == ' ' || c == '\n' || c == '\r' || c == '\t') {
                ++pos_;
            } else {
                break;
            }
        }
    }

    void parse_string() {
        ++pos_;
        while (pos_ < buf_.size()) {
            const char c = buf_[pos_++];
            if (c == '"') return;
            if (c == '\\' && pos_ < buf_.size()) {
                ++pos_;
                ++str_bytes_;
            } else {
                ++str_bytes_;
            }
        }
    }

    void parse_object() {
        ++obj_count_;
        ++pos_;
        skip_ws();
        if (pos_ < buf_.size() && buf_[pos_] == '}') {
            ++pos_;
            return;
        }
        while (pos_ < buf_.size()) {
            skip_ws();
            parse_string();
            skip_ws();
            if (pos_ < buf_.size() && buf_[pos_] == ':') ++pos_;
            parse_value();
            skip_ws();
            if (pos_ < buf_.size() && buf_[pos_] == ',') {
                ++pos_;
            } else if (pos_ < buf_.size() && buf_[pos_] == '}') {
                ++pos_;
                return;
            } else {
                return;
            }
        }
    }

    void parse_array() {
        ++pos_;
        skip_ws();
        if (pos_ < buf_.size() && buf_[pos_] == ']') {
            ++pos_;
            return;
        }
        while (pos_ < buf_.size()) {
            parse_value();
            skip_ws();
            if (pos_ < buf_.size() && buf_[pos_] == ',') {
                ++pos_;
            } else if (pos_ < buf_.size() && buf_[pos_] == ']') {
                ++pos_;
                return;
            } else {
                return;
            }
        }
    }

    void parse_number() {
        std::int64_t sign = 1;
        if (pos_ < buf_.size() && buf_[pos_] == '-') {
            sign = -1;
            ++pos_;
        }
        std::int64_t iv = 0;
        while (pos_ < buf_.size()) {
            const char c = buf_[pos_];
            if (c >= '0' && c <= '9') {
                iv = iv * 10 + static_cast<std::int64_t>(c - '0');
                ++pos_;
            } else {
                break;
            }
        }
        if (pos_ < buf_.size() && buf_[pos_] == '.') {
            ++pos_;
            std::int64_t frac = 0;
            int digits = 0;
            while (pos_ < buf_.size()) {
                const char c = buf_[pos_];
                if (c >= '0' && c <= '9') {
                    if (digits < 2) {
                        frac = frac * 10 + static_cast<std::int64_t>(c - '0');
                        ++digits;
                    }
                    ++pos_;
                } else {
                    break;
                }
            }
            while (digits < 2) {
                frac *= 10;
                ++digits;
            }
            dec_sum_ += sign * (iv * 100 + frac);
        } else {
            int_sum_ += sign * iv;
        }
    }

    std::string_view buf_;
    std::size_t pos_ = 0;
    std::int64_t obj_count_ = 0;
    std::int64_t str_bytes_ = 0;
    std::int64_t int_sum_ = 0;
    std::int64_t dec_sum_ = 0;
    std::int64_t true_count_ = 0;
};

void append_i64(std::string& dst, std::int64_t v) {
    char tmp[32];
    const auto [ptr, ec] = std::to_chars(tmp, tmp + sizeof(tmp), v);
    (void)ec;
    dst.append(tmp, static_cast<std::size_t>(ptr - tmp));
}

}  // namespace

int main() {
    constexpr std::int64_t kCount = 100'000;
    std::string buf;
    buf.reserve(static_cast<std::size_t>(kCount) * 128u + 64u);

    buf.push_back('[');
    for (std::int64_t i = 0; i < kCount; ++i) {
        if (i > 0) buf.push_back(',');
        buf.append("{\"id\":");
        append_i64(buf, i);
        buf.append((i % 3 != 0) ? ",\"active\":true,\"score\":" : ",\"active\":false,\"score\":");
        append_i64(buf, (i * 17) % 1000);
        buf.push_back('.');
        const std::int64_t frac = (i * 31) % 100;
        if (frac < 10) buf.push_back('0');
        append_i64(buf, frac);
        buf.append(((i & 1) == 0) ? ",\"tags\":[\"alpha\"," : ",\"tags\":[\"gamma\",");
        buf.append(((i & 2) == 0) ? "\"beta\"],\"meta\":{\"x\":" : "\"delta\"],\"meta\":{\"x\":");
        append_i64(buf, (i * 13) % 500);
        buf.append(",\"y\":");
        append_i64(buf, -((i * 7) % 500));
        buf.append("}}");
    }
    buf.push_back(']');

    Parser parser(buf);
    parser.parse_value();

    std::printf("RESULT=%lld:%lld:%lld:%lld:%lld\n",
                static_cast<long long>(parser.obj_count()),
                static_cast<long long>(parser.str_bytes()),
                static_cast<long long>(parser.int_sum()),
                static_cast<long long>(parser.dec_sum()),
                static_cast<long long>(parser.true_count()));
    return 0;
}
