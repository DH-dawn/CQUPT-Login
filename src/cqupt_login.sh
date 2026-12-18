#!/bin/sh
# CQUPT-Login 3.0 · ImmortalWrt / OpenWrt
# 每次只运行一次。先手动测试，确认成功后再添加每分钟一次的计划任务。
# 离线自检：sh /root/cqupt_login.sh --self-test

# ==================== 配置区 ====================
USERNAME=''     # 只填账号，不加前缀或运营商后缀
PASSWORD=''     # 填自己的密码，保留单引号
# 运营商选择：移动填 cmcc，电信填 telecom，联通填 unicom
OPERATOR='telecom'
# 认证设备：电脑端填 pc，手机端填 mobile，自动匹配账号前缀、终端参数和 UA
DEVICE='pc'
PC_UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/153.0.0.0 Safari/537.36 Edg/153.0.0.0"
MOBILE_UA="Mozilla/5.0 (Linux; Android 10; zh-cn; MI 8 Build/QKQ1.190828.002) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/115.0.5790.168 Mobile Safari/537.36 XiaoMi/MiuiBrowser/17.5.40216"
# 以下两项取自两端的 4.5.2 认证页面，学校更新页面后可能需要同步调整。
PROGRAM_INDEX='Tvt7Vv1796660704'
PAGE_INDEX='KnmIJs1796660758'
# ================================================

umask 077
export LC_ALL=C
HOST=192.168.200.2
PORTAL="http://$HOST:803/eportal/portal"
REFERER="http://$HOST/"
LOG_FILE=/tmp/cqupt_login.log
LOCK_DIR=/tmp/cqupt_login.v3.lock
CHECK_URL=http://www.msftconnecttest.com/connecttest.txt
unset http_proxy HTTP_PROXY https_proxy HTTPS_PROXY all_proxy ALL_PROXY

log() {
    if [ -f "$LOG_FILE" ] && [ "$(wc -c < "$LOG_FILE")" -gt 65536 ]; then
        mv -f "$LOG_FILE" "$LOG_FILE.old"
    fi
    printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" | tee -a "$LOG_FILE"
}

fail() {
    log "$1"
    exit 1
}

select_device() {
    case "$1" in
        pc)
            LABEL=电脑端
            PREFIX=0
            TERMINAL_TYPE=1
            MAC_TYPE=0
            UA=$PC_UA
            ;;
        mobile)
            LABEL=手机端
            PREFIX=1
            TERMINAL_TYPE=2
            MAC_TYPE=1
            UA=$MOBILE_UA
            ;;
        *) printf '%s\n' 'DEVICE 只能填写 pc 或 mobile' >&2; return 1 ;;
    esac
}

# 一次 awk 处理所有字段，兼容没有 base64、xxd 或 awk xor() 的固件。
# 账号、密码从标准输入读取。不要开启 sh -x 或打印完整请求。
build_query() {
    # 参数依次为裸账号、密码、运营商、出口 IP 和 v。
    printf '%s\n' ",$PREFIX,$1@$3" "$2" "$4" "$UA" "$PROGRAM_INDEX" "$PAGE_INDEX" "$5" |
        awk -v terminal="$TERMINAL_TYPE" -v mac="$MAC_TYPE" '
    function bxor(a,b,    n,p) {
        n=0
        for (p=1; a || b; p*=2) {
            if (a%2 != b%2) n+=p
            a=int(a/2); b=int(b/2)
        }
        return n
    }
    function b64(s,    i,n,x,y,z,out) {
        n=length(s)
        for (i=1; i<=n; i+=3) {
            x=ord[substr(s,i,1)]
            y=ord[substr(s,i+1,1)]+0
            z=ord[substr(s,i+2,1)]+0
            out=out substr(abc,1+int(x/4),1) substr(abc,1+(x%4)*16+int(y/16),1)
            out=out (i+1<=n ? substr(abc,1+(y%16)*4+int(z/64),1) : "=")
            out=out (i+2<=n ? substr(abc,1+z%64,1) : "=")
        }
        return out
    }
    function enc(s,    i,out) {
        for (i=1; i<=length(s); i++) out=out hex[substr(s,i,1)]
        return out
    }
    BEGIN {
        abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        for (i=1; i<256; i++) ord[sprintf("%c",i)]=i
    }
    { a[NR]=$0 }
    END {
        if (NR!=7 || a[1]=="" || a[2]=="") exit 1
        ip=a[3]; key=0
        for (i=1; i<=length(ip); i++) key=bxor(key,ord[substr(ip,i,1)])
        for (c in ord) hex[c]=sprintf("%02x",bxor(ord[c],key))
        printf "callback=%s&login_method=%s&is_base64encode=%s",enc("dr1003"),enc("1"),enc("1")
        printf "&user_account=%s&user_password=%s",enc(b64(a[1])),enc(b64(a[2]))
        printf "&wlan_user_ip=%s&wlan_user_ipv6=&wlan_user_mac=%s",enc(ip),enc("000000000000")
        printf "&wlan_vlan_id=%s&wlan_ac_ip=&wlan_ac_name=&authex_enable=",enc("0")
        printf "&jsVersion=%s&uuid=&terminal_type=%s&lang=%s",enc("4.5.2"),enc(terminal),enc("zh-cn")
        printf "&user_agent=%s&enable_r3=%s&mac_type=%s&rcn=",enc(a[4]),enc("0"),enc(mac)
        printf "&operate=%s&business_type=%s",enc("portal_login"),enc("1")
        printf "&program_index=%s&page_index=%s&encrypt=1&v=%s&lang=zh\n",enc(a[5]),enc(a[6]),a[7]
    }'
}

# 只接受预期回调中的明确成功值，避免把 HTML 错误页和 result=10 误判成成功。
portal_success() {
    printf '%s\n' "$1" | grep -Eq '^[[:space:]]*dr1003\([[:space:]]*\{[[:space:]]*([^{}]*,[[:space:]]*)?"result"[[:space:]]*:[[:space:]]*("1"|1)[[:space:]]*(,[^{}]*)?\}[[:space:]]*\)[[:space:]]*;?[[:space:]]*$'
}

check_sample() {
    select_device "$1" || return 1
    sample=$(build_query demo abc telecom 10.0.100.107 1234) || return 1
    case "$sample" in
        "callback=7c6a2928282b&login_method=29&is_base64encode=29&user_account=$2&user_password=414f5272&"*\
"&jsVersion=2c362d362a&uuid=&terminal_type=$3&"*\
"&mac_type=$4&"*) return 0 ;;
        *) echo "自检失败：$1 参数编码异常"; return 1 ;;
    esac
}

select_device "$DEVICE" || exit 2
if [ "${1:-}" = --self-test ]; then
    check_sample pc 545c596b425f4e6c7a285a28424f6074412a216c 29 28 || exit 1
    check_sample mobile 545c5d6b425f4e6c7a285a28424f6074412a216c 2a 29 || exit 1
    if portal_success 'dr1003({"result":1,"msg":"OK"})' &&
       portal_success 'dr1003({"result":"1"})' &&
       ! portal_success 'dr1003({"result":10})' &&
       ! portal_success '<html>error</html>'; then
        echo '离线自检通过，未发出网络请求。'
        exit 0
    fi
    echo '自检失败：响应判断异常'
    exit 1
fi

case "${1:-}" in
    ''|--login) ;;
    *) echo '用法: cqupt_login.sh [--self-test|--login]'; exit 2 ;;
esac
case "$OPERATOR" in
    cmcc|telecom|unicom) ;;
    *) fail '运营商配置无效，请填写 cmcc、telecom 或 unicom。' ;;
esac
[ -n "$USERNAME" ] && [ -n "$PASSWORD" ] || fail '请先填写 USERNAME 和 PASSWORD。'
case "$USERNAME" in
    *,*|*@*) fail 'USERNAME 只填账号，脚本会自动拼接前缀和运营商。' ;;
esac

if command -v curl >/dev/null 2>&1; then
    CLIENT=curl
elif command -v wget >/dev/null 2>&1; then
    CLIENT=wget
else
    fail '未找到 curl 或 wget。'
fi

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    [ -s "$LOCK_DIR/pid" ] || { sleep 1; [ -s "$LOCK_DIR/pid" ] || fail "锁目录缺少 PID，请核实 $LOCK_DIR。"; }
    read -r pid < "$LOCK_DIR/pid" || exit 0
    case "$pid" in ''|*[!0-9]*) exit 1 ;; esac
    kill -0 "$pid" 2>/dev/null && exit 0
    rm -f "$LOCK_DIR/pid"
    rmdir "$LOCK_DIR" 2>/dev/null && mkdir "$LOCK_DIR" 2>/dev/null || exit 0
fi
trap 'rm -f "$LOCK_DIR/pid"; rmdir "$LOCK_DIR" 2>/dev/null' EXIT
trap 'exit 1' HUP INT TERM
echo "$$" > "$LOCK_DIR/pid" || exit 1

# 检查预期正文，避免把返回 HTTP 200 的校园网登录页当作外网已通。
online() {
    if [ "$CLIENT" = curl ]; then
        body=$(curl -q -fs -m 5 "$CHECK_URL" 2>/dev/null) || return 1
    else
        body=$(wget -q -T 5 -O - "$CHECK_URL" 2>/dev/null) || return 1
    fi
    [ "$body" = 'Microsoft Connect Test' ]
}

if [ "${1:-}" != --login ] && online; then
    [ -t 1 ] && echo '外网已通，跳过认证。'
    exit 0
fi

IP=$(ip route get "$HOST" 2>/dev/null | awk '
    {for (i=1;i<NF;i++) if ($i=="src") {print $(i+1); exit}}')
case "$IP" in
    ''|0.*|127.*|*[!0-9.]*) fail '无法获得校园网出口 IPv4，请检查 WAN 和 ip route get 192.168.200.2。' ;;
esac
V=$(( ($(date +%s) + $$) % 9990 + 10 ))
QUERY=$(build_query "$USERNAME" "$PASSWORD" "$OPERATOR" "$IP" "$V") ||
    fail '参数生成失败，请检查配置是否含换行，并运行 --self-test。'

log "正在发起${LABEL}认证（$CLIENT，端口 803）"
if [ "$CLIENT" = curl ]; then
    # URL 从标准输入送入 curl，不把认证参数放入 curl 命令行。
    result=$(printf 'url = "%s/login?%s"\n' "$PORTAL" "$QUERY" |
        curl -q -s -m 10 -A "$UA" -e "$REFERER" -H 'Accept-Encoding: identity' \
             -w '\n%{http_code}' -K - 2>/dev/null) || fail "curl 请求失败，退出码 $?。"
    code=$(printf '%s\n' "$result" | tail -n 1)
    [ "$code" = 200 ] || fail "认证接口返回 HTTP $code。"
    RESP=${result%$code}
else
    RESP=$(wget -q -T 10 -O - -U "$UA" --header="Referer: $REFERER" \
        --header='Accept-Encoding: identity' "$PORTAL/login?$QUERY" 2>/dev/null) ||
        fail "wget 请求失败，退出码 $?。"
fi

if portal_success "$RESP"; then
    log 'Portal 认证成功（result=1）。'
    sleep 2
    online || log '认证已通过，但外网检测暂未通过，请用浏览器确认。'
    exit 0
fi
case "$RESP" in
    *dr1003\(*)
        if online; then
            log 'Portal 未返回成功，但外网已通。'
            exit 0
        fi
        rc=$(printf '%s\n' "$RESP" | sed -n 's/.*"result"[[:space:]]*:[[:space:]]*"*\([-0-9][0-9]*\).*/\1/p' | head -n 1)
        fail "认证未通过（result=${rc:-未知}），请核对账号、密码、运营商及页面配置。" ;;
    *'<html'*|*'<!DOCTYPE'*) fail '认证接口返回 HTML，请核对校园网认证页面和端口。' ;;
    '') fail '认证接口返回空响应。' ;;
    *) fail '未识别的认证响应，请核对当前页面的回调格式。' ;;
esac
