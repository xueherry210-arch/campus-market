"""
毕业季校园二手交易平台
一个简单的 Streamlit 应用，让校园里的同学可以发布和浏览二手商品。
"""

import streamlit as st
import sqlite3
import os

# ============================================================
# 页面配置：标题、图标、布局
# ============================================================
st.set_page_config(
    page_title="校园二手集市",
    page_icon="🎓",
    layout="wide",
)

# ============================================================
# 路径配置：数据库和图片存在项目文件夹下
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "market.db")
IMAGE_DIR = os.path.join(BASE_DIR, "images")

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(IMAGE_DIR, exist_ok=True)

# ============================================================
# 可配置的分类和宿舍楼（按你学校的实际情况改就行）
# ============================================================
CATEGORIES = [
    "📚 教材教辅",
    "💻 数码电子",
    "🛏️ 生活用品",
    "👕 衣物鞋包",
    "🎧 运动娱乐",
    "🏠 宿舍神器",
    "🎨 文具画材",
    "📦 其他",
]

DORM_BUILDINGS = [
    "桃1栋", "桃2栋", "桃3栋", "桃4栋", "桃5栋", "桃6栋",
    "桃7栋", "桃8栋", "桃9栋", "桃10栋", "桃11栋", "桃12栋",
    "桃13栋", "桃14栋", "桃15栋", "桃16栋", "桃17栋", "桃18栋",
    "成园1栋", "成园2栋", "成园3栋", "成园4栋", "成园5栋", "成园6栋",
    "校外",
]

# ============================================================
# 数据库操作（SQLite，单文件数据库，零配置）
# ============================================================

def get_db():
    """获取数据库连接。check_same_thread=False 是 Streamlit 必需的。"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # 让查询结果可以用列名访问
    return conn


def init_db():
    """创建商品表（如果不存在的话）"""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            price REAL DEFAULT 0,
            category TEXT DEFAULT '📦 其他',
            dorm_building TEXT DEFAULT '',
            wechat_id TEXT NOT NULL,
            is_clearance INTEGER DEFAULT 0,
            negotiable INTEGER DEFAULT 0,
            image_path TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            status TEXT DEFAULT 'active'
        )
    """)
    conn.commit()
    conn.close()


def add_item(title, description, price, category, dorm_building,
             wechat_id, is_clearance, negotiable, image_file):
    """添加新商品，返回商品ID"""
    conn = get_db()

    # 先插入记录（图片路径先空着）
    conn.execute("""
        INSERT INTO items (title, description, price, category,
                          dorm_building, wechat_id, is_clearance, negotiable)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (title, description, price, category, dorm_building,
          wechat_id, is_clearance, negotiable))
    conn.commit()

    # 获取刚插入的商品ID
    cur = conn.execute("SELECT last_insert_rowid()")
    item_id = cur.fetchone()[0]

    # 如果有图片，保存到 images 文件夹
    image_path = ""
    if image_file is not None:
        ext = ".jpg"
        if image_file.type == "image/png":
            ext = ".png"
        elif image_file.type == "image/gif":
            ext = ".gif"

        filename = f"item_{item_id}{ext}"
        image_path = os.path.join(IMAGE_DIR, filename)
        with open(image_path, "wb") as f:
            f.write(image_file.getbuffer())

        conn.execute(
            "UPDATE items SET image_path=? WHERE id=?", (image_path, item_id))
        conn.commit()

    conn.close()
    return item_id


def get_items(category=None, search="", zone="all", sort_by="time"):
    """查询商品列表"""
    conn = get_db()

    query = "SELECT * FROM items WHERE status='active'"
    params = []

    # 专区筛选
    if zone == "clearance":
        query += " AND is_clearance=1"
    elif zone == "regular":
        query += " AND is_clearance=0"

    # 分类筛选
    if category and category != "全部":
        query += " AND category=?"
        params.append(category)

    # 关键词搜索（搜标题和描述）
    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    # 排序
    if sort_by == "time":
        query += " ORDER BY created_at DESC"
    elif sort_by == "price_low":
        query += " ORDER BY price ASC"
    elif sort_by == "price_high":
        query += " ORDER BY price DESC"

    items = conn.execute(query, params).fetchall()
    conn.close()
    return items


def get_item(item_id):
    """获取单个商品详情"""
    conn = get_db()
    item = conn.execute(
        "SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    conn.close()
    return item


def delete_item(item_id):
    """软删除商品（不会真的删数据，只是标记为删除）"""
    conn = get_db()
    conn.execute("UPDATE items SET status='deleted' WHERE id=?", (item_id,))
    conn.commit()
    conn.close()


def mark_sold(item_id):
    """标记商品为已售出"""
    conn = get_db()
    conn.execute("UPDATE items SET status='sold' WHERE id=?", (item_id,))
    conn.commit()
    conn.close()


# ============================================================
# 启动时初始化数据库
# ============================================================
init_db()

# ============================================================
# 页面状态管理：用 session_state 记住当前在哪个页面
# ============================================================
if "page" not in st.session_state:
    st.session_state.page = "browse"
if "selected_item" not in st.session_state:
    st.session_state.selected_item = None
if "zone" not in st.session_state:
    st.session_state.zone = "clearance"


# ---- 页面跳转函数 ----
def go_browse():
    st.session_state.page = "browse"
    st.session_state.selected_item = None


def go_post():
    st.session_state.page = "post"


def go_detail(item_id):
    st.session_state.page = "detail"
    st.session_state.selected_item = item_id


def go_my_listings():
    st.session_state.page = "my_listings"


# ============================================================
# 侧边栏：导航 & 专区切换
# ============================================================
with st.sidebar:
    st.title("🎓 校园二手集市")
    st.caption("毕业季 · 好物不浪费")

    st.divider()

    # 主导航
    col1, col2 = st.columns(2)
    with col1:
        btn_type = "primary" if st.session_state.page == "browse" else "secondary"
        if st.button("🏠 逛集市", use_container_width=True, type=btn_type,
                     key="nav_browse"):
            go_browse()
            st.rerun()
    with col2:
        btn_type = "primary" if st.session_state.page == "post" else "secondary"
        if st.button("📝 发布", use_container_width=True, type=btn_type,
                     key="nav_post"):
            go_post()
            st.rerun()

    col3, col4 = st.columns(2)
    with col3:
        btn_type = "primary" if st.session_state.page == "my_listings" else "secondary"
        if st.button("📋 我的发布", use_container_width=True, type=btn_type,
                     key="nav_my"):
            go_my_listings()
            st.rerun()

    st.divider()

    # 专区切换（只在浏览页显示）
    if st.session_state.page == "browse":
        st.subheader("📂 专区切换")
        zone_map = {
            "clearance": "🔥 毕业清仓专区",
            "regular": "📦 日常闲置专区",
            "all": "🎪 全部商品",
        }
        for key, label in zone_map.items():
            btn_type = "primary" if st.session_state.zone == key else "secondary"
            if st.button(label, use_container_width=True, type=btn_type,
                         key=f"zone_{key}"):
                st.session_state.zone = key
                st.rerun()

    st.divider()
    st.caption("💡 发布时留下微信号，买家直接联系你")
    st.caption("🏫 仅限本校同学使用")


# ============================================================
# 页面 1：逛集市（商品列表）
# ============================================================
if st.session_state.page == "browse":

    zone_titles = {
        "clearance": "🔥 毕业清仓专区",
        "regular": "📦 日常闲置专区",
        "all": "🎪 全部商品",
    }
    st.header(zone_titles.get(st.session_state.zone, "全部商品"))

    # ---- 搜索 & 筛选栏 ----
    col1, col2, col3 = st.columns([3, 2, 2])
    with col1:
        search = st.text_input(
            "搜索", placeholder="🔍 输入关键词搜索...",
            label_visibility="collapsed"
        )
    with col2:
        category_filter = st.selectbox(
            "分类", ["全部"] + CATEGORIES,
            label_visibility="collapsed"
        )
    with col3:
        sort_options = {
            "time": "🕐 最新发布",
            "price_low": "💰 价格从低到高",
            "price_high": "💰 价格从高到低",
        }
        sort_by = st.selectbox(
            "排序", list(sort_options.keys()),
            format_func=lambda x: sort_options[x],
            label_visibility="collapsed"
        )

    # ---- 获取商品 ----
    items = get_items(
        category=category_filter if category_filter != "全部" else None,
        search=search,
        zone=st.session_state.zone,
        sort_by=sort_by,
    )

    # ---- 展示商品卡片 ----
    if not items:
        st.info("📭 这个专区还没有商品，快来发布第一个吧！")
    else:
        st.caption(f"共找到 {len(items)} 件商品")

        # 每行 3 个卡片
        for i in range(0, len(items), 3):
            cols = st.columns(3)
            for j in range(3):
                idx = i + j
                if idx >= len(items):
                    break

                item = items[idx]
                with cols[j]:
                    with st.container(border=True):
                        # 图片
                        if item["image_path"] and os.path.exists(item["image_path"]):
                            st.image(item["image_path"], use_container_width=True)
                        else:
                            # 没有图片时显示占位区域
                            st.markdown("""
                            <div style="width:100%;height:200px;
                                        background:#f1f5f9;border-radius:12px;
                                        display:flex;align-items:center;
                                        justify-content:center;font-size:48px;">
                                📷
                            </div>
                            """, unsafe_allow_html=True)

                        # 标签行
                        tag_parts = []
                        if item["is_clearance"]:
                            tag_parts.append("🔥清仓")
                        if item["negotiable"]:
                            tag_parts.append("💬可议价")
                        if tag_parts:
                            st.caption("  ".join(tag_parts))

                        # 标题
                        st.subheader(item["title"])

                        # 价格
                        if item["price"] > 0:
                            st.markdown(f"### ¥{item['price']:.2f}")
                        else:
                            st.markdown("### 🆓 免费/面议")

                        # 信息
                        st.caption(
                            f"{item['category']}  |  "
                            f"{item['dorm_building'] or '未填位置'}  |  "
                            f"{item['created_at'][:10]}"
                        )

                        # 进入详情
                        if st.button("查看详情 →", key=f"card_{item['id']}",
                                     use_container_width=True):
                            go_detail(item["id"])
                            st.rerun()


# ============================================================
# 页面 2：发布商品
# ============================================================
elif st.session_state.page == "post":
    st.header("📝 发布商品")

    with st.form("post_form", clear_on_submit=True):
        # 第一行：商品名称 + 价格
        c1, c2 = st.columns([3, 1])
        with c1:
            title = st.text_input(
                "商品名称 *",
                placeholder="例如：考研数学全书（只用过两周）",
            )
        with c2:
            price = st.number_input(
                "价格（元）", min_value=0.0, step=1.0, format="%.2f",
            )

        # 第二行：分类 + 宿舍楼
        c1, c2 = st.columns(2)
        with c1:
            category = st.selectbox("分类", CATEGORIES)
        with c2:
            dorm_building = st.selectbox(
                "宿舍楼（方便买家上门自取）",
                [""] + DORM_BUILDINGS,
            )

        # 商品描述
        description = st.text_area(
            "商品描述",
            placeholder="新旧程度、有无瑕疵、用了多久……写得越详细，卖得越快！",
            max_chars=500,
        )

        # 第三行：清仓标记 + 可议价
        c1, c2 = st.columns(2)
        with c1:
            is_clearance = st.checkbox("🔥 毕业清仓（会优先展示在清仓专区）", value=True)
        with c2:
            negotiable = st.checkbox("💬 接受议价", value=True)

        # 图片上传
        image_file = st.file_uploader(
            "商品图片（可选，支持 jpg/png/gif）",
            type=["jpg", "jpeg", "png", "gif"],
        )

        # 微信号
        wechat_id = st.text_input(
            "你的微信号 *",
            placeholder="买家将通过这个微信号联系你",
        )

        # 提交
        submitted = st.form_submit_button(
            "📢 发布商品", type="primary", use_container_width=True,
        )

        if submitted:
            # 表单验证
            if not title.strip():
                st.error("❌ 请输入商品名称")
            elif not wechat_id.strip():
                st.error("❌ 请输入微信号，买家需要通过微信联系你")
            else:
                item_id = add_item(
                    title=title.strip(),
                    description=description.strip(),
                    price=price,
                    category=category,
                    dorm_building=dorm_building,
                    wechat_id=wechat_id.strip(),
                    is_clearance=1 if is_clearance else 0,
                    negotiable=1 if negotiable else 0,
                    image_file=image_file,
                )
                st.success(f"✅ 发布成功！商品已上架")
                st.balloons()

    # 快捷操作
    st.divider()
    c1, c2, _ = st.columns([1, 1, 2])
    with c1:
        if st.button("📝 继续发布下一件", use_container_width=True):
            st.rerun()
    with c2:
        if st.button("🏠 去集市看看", use_container_width=True):
            go_browse()
            st.rerun()


# ============================================================
# 页面 3：商品详情
# ============================================================
elif st.session_state.page == "detail":
    item_id = st.session_state.selected_item

    if item_id is None:
        st.warning("未选择商品")
        go_browse()
        st.rerun()

    item = get_item(item_id)
    if item is None:
        st.warning("商品不存在或已下架")
        go_browse()
        st.rerun()

    # 返回按钮
    if st.button("← 返回列表"):
        go_browse()
        st.rerun()

    # 图片
    if item["image_path"] and os.path.exists(item["image_path"]):
        st.image(item["image_path"], width=500)

    # 标签
    tag_parts = []
    if item["is_clearance"]:
        tag_parts.append("🔥 毕业清仓")
    if item["negotiable"]:
        tag_parts.append("💬 接受议价")
    if tag_parts:
        st.caption(" | ".join(tag_parts))

    # 标题 + 价格
    st.title(item["title"])
    if item["price"] > 0:
        st.markdown(f"## ¥{item['price']:.2f}")
    else:
        st.markdown("## 🆓 免费/面议")

    st.divider()

    # 信息网格
    c1, c2 = st.columns(2)
    with c1:
        st.caption("📂 分类")
        st.write(item["category"])

        st.caption("📍 宿舍楼")
        st.write(item["dorm_building"] or "未填写")

    with c2:
        st.caption("🕐 发布时间")
        st.write(item["created_at"])

        st.caption("📌 状态")
        status_map = {"active": "✅ 在售", "sold": "🔴 已售出"}
        st.write(status_map.get(item["status"], item["status"]))

    st.divider()

    # 描述
    st.subheader("📝 商品描述")
    if item["description"]:
        st.write(item["description"])
    else:
        st.caption("卖家比较懒，没有写描述……")

    st.divider()

    # 联系方式
    st.subheader("📱 联系卖家")
    st.info(f"**微信号：{item['wechat_id']}**")
    st.code(item["wechat_id"], language=None)
    st.caption("👆 选中上方微信号，复制到微信添加好友")


# ============================================================
# 页面 4：我的发布（管理）
# ============================================================
elif st.session_state.page == "my_listings":
    st.header("📋 我的发布")

    wechat_id = st.text_input(
        "输入你的微信号查看你发布过的商品",
        placeholder="微信号",
    )

    if wechat_id:
        conn = get_db()
        items = conn.execute(
            "SELECT * FROM items WHERE wechat_id=? AND status!='deleted' "
            "ORDER BY created_at DESC",
            (wechat_id.strip(),)
        ).fetchall()
        conn.close()

        if not items:
            st.info("📭 这个微信号没有发布记录")
        else:
            st.caption(f"共 {len(items)} 件商品")

            for item in items:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([1, 3, 2])

                    with c1:
                        if item["image_path"] and os.path.exists(item["image_path"]):
                            st.image(item["image_path"], width=120)
                        else:
                            st.markdown("""
                            <div style="width:120px;height:120px;
                                        background:#f1f5f9;border-radius:8px;
                                        display:flex;align-items:center;
                                        justify-content:center;font-size:36px;">
                                📷
                            </div>
                            """, unsafe_allow_html=True)

                    with c2:
                        emoji = "✅" if item["status"] == "active" else "🔴"
                        status_text = "在售" if item["status"] == "active" else "已售出"
                        st.subheader(item["title"])
                        st.caption(
                            f"{emoji} {status_text}  |  "
                            f"{item['category']}  |  "
                            f"¥{item['price']:.2f}"
                        )
                        st.caption(f"发布于 {item['created_at']}")

                    with c3:
                        if item["status"] == "active":
                            ca, cb = st.columns(2)
                            with ca:
                                if st.button("✅ 标记已售", key=f"sold_{item['id']}"):
                                    mark_sold(item["id"])
                                    st.rerun()
                            with cb:
                                if st.button("🗑️ 删除", key=f"del_{item['id']}"):
                                    delete_item(item["id"])
                                    st.rerun()
                        else:
                            if st.button("🗑️ 删除记录", key=f"del2_{item['id']}"):
                                delete_item(item["id"])
                                st.rerun()
    else:
        st.info("👆 在上方输入你的微信号，查看你发布过的商品")

# ============================================================
# 页脚
# ============================================================
st.sidebar.divider()
st.sidebar.caption("Built with ❤️ for 毕业季")
st.sidebar.caption("Powered by Streamlit")
