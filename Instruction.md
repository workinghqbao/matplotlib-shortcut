# Display Engine --- Structure & Transform Flow

  

> \[!summary\] `update()` = nối **data dependency**\

> `_cal()` = function → dữ liệu\

> `coordinate` = tọa độ **gốc**\

> `_render()` = coordinate gốc → transform chain → Matplotlib

>

> `_ax` là **hub (trung tâm điều phối)**: giữ objects và transforms của

> cùng một coordinate space.

  

------------------------------------------------------------------------

  

## 1. Cây cấu trúc toàn bộ

  

``` text

display

│

├── __init__()

│   ├── span

│   ├── step

│   ├── neg

│   ├── build_en

│   ├── points

│   └── axes[]

│

├── ax(row, col)

│   ├── tạo _ax(self, row, col)

│   ├── axes.append(ax)

│   └── return ax

│

├── get_fig_gs()

│   ├── đọc tất cả axes

│   ├── tìm row_max / col_max

│   └── tạo GridSpec

│

└── build()

    ├── plt.figure()

    ├── get_fig_gs()

    └── for ax in axes

            └── ax._build(fig_gs)

```

  

Mỗi `_ax` là một container:

  

``` text

_ax

│

├── display ─────────────→ display cha

├── points ──────────────→ display.points

├── row

├── col

│

├── obj

│   ├── "plot"[]

│   │   ├── _plot

│   │   └── ...

│   │

│   ├── "scatter"[]

│   │   ├── _scatter

│   │   └── ...

│   │

│   └── "slider"[]

│       ├── _slider

│       └── ...

│

└── transforms[]

    ├── _transform

    └── ...

```

  

------------------------------------------------------------------------

  

## 2. `_ax` --- trung tâm điều phối

  

``` text

_ax

│

├── _build(fig_gs)

│   ├── fig.add_subplot(...)

│   ├── plot._build(...)

│   ├── scatter._build(...)

│   └── slider._build(...)

│

├── plot(...)

│   ├── tạo _plot

│   ├── obj["plot"].append(...)

│   └── return plot

│

├── scatter(...)

│   ├── tạo _scatter

│   ├── obj["scatter"].append(...)

│   └── return scatter

│

├── slider(...)

│   ├── tạo _slider

│   ├── obj["slider"].append(...)

│   └── return slider

│

└── transform(func, control, axis)

    ├── tạo _transform

    ├── transforms.append(...)

    └── return transform

```

  

Public API có cùng pattern:

  

``` text

a1.plot(...)

a1.scatter(...)

a1.slider(...)

a1.transform(...)

  

        ↓

  

tạo internal object

        ↓

lưu object vào _ax

        ↓

return object

```

  

------------------------------------------------------------------------

  

## 3. `_dynamic` --- quản lý input của function

  

`_plot` và `_scatter` kế thừa `_dynamic`:

  

``` text

             _dynamic

             /      \

            ▼        ▼

         _plot    _scatter

```

  

Cấu trúc:

  

``` text

_dynamic

│

├── link_dict = {}

│

├── update(...)

│   ├── link_dict[name] = obj

│   └── nếu obj có .val

│       └── obj._import(self)

│

├── _get_value

│   └── với từng obj:

│       ├── có .points → obj.points

│       ├── có .val    → obj.val

│       └── còn lại    → obj

│

└── _cal()

    └── self.func(**self._get_value)

        └── self.y

```

  

Ví dụ:

  

``` python

p1.update({

    "x": d1.points,

    "t": s1

})

```

  

sinh ra:

  

``` text

p1.link_dict

├── "x" → d1.points

└── "t" → s1

           └── s1._import(p1)

```

  

Do đó `s1` biết rằng khi nó thay đổi thì `p1` cần được update.

  

------------------------------------------------------------------------

  

## 4. `_plot`

  

### Line graph

  

``` text

_plot._build()

    │

    ├── _cal()

    │   ├── _get_value

    │   ├── func(**value)

    │   └── self.y

    │

    ├── column_stack(points, y)

    │

    ├── self.coordinate

    │

    └── LineCollection([coordinate])

```

  

`self.coordinate` là **tọa độ gốc**, chưa transform.

  

### Grid

  

``` text

display.points

      ↓

   meshgrid

      ↓

 ┌────┴────┐

 ▼         ▼

vertical horizontal

 └────┬────┘

      ↓

 concatenate

      ↓

self.coordinate

      ↓

LineCollection

```

  

Grid có thể có shape:

  

``` text

(lines, points, 2)

```

  

trong khi line graph thường là:

  

``` text

(points, 2)

```

  

Transform vẫn dùng chung được vì coordinate luôn có `(x, y)` ở dimension

cuối.

  

------------------------------------------------------------------------

  

## 5. Data update của `_plot`

  

``` text

_plot._update()

      ↓

    _cal()

      ↓

func(**_get_value)

      ↓

    self.y

      ↓

column_stack(points, y)

      ↓

self.coordinate GỐC

      ↓

   _render()

      ↓

ax._apply_transform(coordinate)

      ↓

 transformed coordinate

      ↓

 _set_coor()

      ↓

 Matplotlib

```

  

> \[!important\] Data update **tạo lại coordinate gốc**, rồi mới render

> qua transform hiện tại.

  

------------------------------------------------------------------------

  

## 6. `_scatter`

  

``` text

_scatter : _dynamic

│

├── pointer

│   ├── _cal()

│   ├── y

│   ├── column_stack(points, y)

│   └── coordinate (N, 2)

│

└── space

    ├── meshgrid()

    ├── ravel()

    ├── column_stack()

    └── coordinate (N, 2)

```

  

Render:

  

``` text

_scatter._render()

       ↓

ax._apply_transform(coordinate)

       ↓

 transformed coordinate

       ↓

_set_coor()

       ↓

set_offsets()

       ↓

Matplotlib

```

  

Plot và scatter khác chủ yếu ở bước cuối:

  

``` text

             transformed coordinate

                    │

          ┌─────────┴─────────┐

          ▼                   ▼

        _plot              _scatter

          │                   │

   set_segments()        set_offsets()

          │                   │

          └─────────┬─────────┘

                    ▼

                Matplotlib

```

  

------------------------------------------------------------------------

  

## 7. `_transform`

  

Một transform giữ:

  

``` text

_transform

├── ax

├── func

├── control

└── axis

```

  

Khi gọi:

  

``` python

a1.transform(

    lambda y: np.abs(y),

    s2,

    axis=1

)

```

  

flow tạo object:

  

``` text

a1.transform(...)

      ↓

_ax.transform()

      ↓

T1 = _transform(a1, func, s2, axis=1)

      │

      ├── s2._import(T1)

      │

      └── a1.transforms.append(T1)

```

  

Vì vậy `T1` được nối vào **hai nơi**:

  

``` text

                 T1

               /    \

              ▼      ▼

     a1.transforms  s2.update_list

```

  

-   `a1.transforms`: để T1 nằm trong transform chain.

-   `s2.update_list`: để slider có thể kích T1 khi thay đổi.

  

------------------------------------------------------------------------

  

## 8. `transform.apply()` --- nơi transform thật sự được tính

  

``` text

T1.apply(coor)

      ↓

  coor.copy()

      ↓

old = coor[..., axis]

      │

      ├──────────────────────┐

      │                      │

      ▼                      ▼

old × (1-ratio)          func(old)

                             ↓

                            new

                             ↓

                        new × ratio

      │                      │

      └──────────┬───────────┘

                 ↓

        transformed axis

                 ↓

      coor[..., axis] = ...

                 ↓

            return coor

```

  

Trong đó:

  

``` text

ratio = control.val

      = s2.val

```

  

Ví dụ `axis=1`:

  

``` text

(x, y)

    ↑

transform dimension này

```

  

Nếu:

  

``` python

func = np.abs

```

  

thì:

  

``` text

ratio = 0   → y

ratio = 0.5 → y*0.5 + |y|*0.5

ratio = 1   → |y|

```

  

------------------------------------------------------------------------

  

## 9. Transform chain

  

Nếu có:

  

``` python

a1.transform(f1, s1, axis=0)

a1.transform(f2, s2, axis=1)

a1.transform(f3, s3, axis=0)

```

  

thì:

  

``` text

a1.transforms

  

T1 → T2 → T3

```

  

`_apply_transform()` chạy:

  

``` text

original coordinate

       ↓

   T1.apply()

       ↓

     coor₁

       ↓

   T2.apply()

       ↓

     coor₂

       ↓

   T3.apply()

       ↓

     coor₃

       ↓

     return

```

  

Mỗi transform nhận kết quả của transform trước.

  

------------------------------------------------------------------------

  

## 10. `_slider` và callback

  

Slider giữ:

  

``` text

_slider

├── ax

├── name

├── start / stop / init

├── step

├── axis

└── update_list[]

```

  

Object đăng ký với slider bằng:

  

``` text

_slider._import(value)

        ↓

update_list.append(value)

```

  

Đến `_slider._build()`:

  

``` text

for value in update_list

        ↓

build.on_changed(value._update)

```

  

Đây là lúc dependency được biến thành **callback thật của Matplotlib**.

  

------------------------------------------------------------------------

  

# 11. Ai kích Transform?

  

Đây là flow quan trọng nhất.

  

> \[!important\] **Slider `s2` là đứa kích transform.**

>

> Nhưng `s2` không gọi `apply()` trực tiếp. Nó kích một chuỗi callback

> để cả axis được render lại.

  

### Bước 1 --- tạo transform

  

``` python

a1.transform(func, s2, axis=1)

```

  

↓

  

``` text

_transform.__init__()

        ↓

self.control = s2

        ↓

self.control._import(self)

        ↓

s2._import(T1)

        ↓

s2.update_list.append(T1)

```

  

Lúc này chỉ mới tạo connection:

  

``` text

s2 ─────────→ T1

```

  

Chưa có transform nào được chạy.

  

### Bước 2 --- `build()` đăng ký callback

  

Khi:

  

``` python

d1.build()

```

  

slider chạy `_build()`:

  

``` text

s2._build()

    ↓

for value in update_list

    ↓

build.on_changed(value._update)

```

  

Vì `value = T1`:

  

``` text

s2.build.on_changed(T1._update)

```

  

Từ đây Matplotlib biết:

  

``` text

s2 thay đổi → gọi T1._update()

```

  

### Bước 3 --- user kéo `s2`

  

``` text

USER

 ↓

s2

 ↓

Matplotlib "changed" event

 ↓

T1._update()

```

  

`T1._update()` không tự transform coordinate:

  

``` text

T1._update()

     ↓

a1._update_transform()

```

  

Nó chỉ báo cho axis:

  

> Transform đã thay đổi, render lại các object.

  

### Bước 4 --- `_ax` gọi tất cả object render lại

  

``` text

a1._update_transform()

        │

        ├── p1._render()

        ├── grid._render()

        └── scatter._render()

```

  

### Bước 5 --- `_render()` mới yêu cầu apply transform

  

Ví dụ:

  

``` text

p1._render()

      ↓

a1._apply_transform(p1.coordinate)

      ↓

T1.apply(coor)

```

  

**`T1.apply()` mới là chỗ thực sự tính coordinate mới.**

  

Toàn bộ flow:

  

``` text

                    USER

                      │

                      ▼

                     s2

                      │

               changed event

                      │

                      ▼

                 T1._update()

                      │

          báo transform đã đổi

                      │

                      ▼

            a1._update_transform()

                      │

        ┌─────────────┼─────────────┐

        ▼             ▼             ▼

   p1._render()  grid._render()  scatter._render()

        │             │             │

        └─────────────┼─────────────┘

                      ▼

             a1._apply_transform()

                      │

                      ▼

                  T1.apply()

                      │

              TÍNH TRANSFORM

                      │

                      ▼

                 _set_coor()

                      │

                      ▼

                  Matplotlib

```

  

### Ba vai trò cần phân biệt

  

``` text

s2

│

└── KÍCH EVENT

        ↓

T1._update()

│

└── BÁO AXIS RENDER LẠI

        ↓

a1._update_transform()

│

└── GỌI CÁC OBJECT

        ↓

object._render()

│

└── XIN AXIS APPLY TRANSFORM

        ↓

a1._apply_transform()

│

└── CHẠY TRANSFORM CHAIN

        ↓

T1.apply()

   ↑

   └── ĐÂY mới là nơi tính transform

```

  

------------------------------------------------------------------------

  

## 12. Hai loại slider connection

  

### Slider làm parameter --- ví dụ `s1`

  

``` python

p1.update("t", s1)

```

  

Connection:

  

``` text

p1.update()

    ↓

p1.link_dict["t"] = s1

    ↓

s1._import(p1)

    ↓

s1.update_list

└── p1

```

  

Runtime:

  

``` text

s1 changes

    ↓

p1._update()

    ↓

p1._cal()

    ↓

coordinate gốc mới

    ↓

p1._render()

    ↓

transform chain

    ↓

Matplotlib

```

  

`s1` thay **data/function**.

  

### Slider làm transform control --- ví dụ `s2`

  

``` python

a1.transform(..., s2, ...)

```

  

Connection:

  

``` text

s2

 ↓

T1._update()

 ↓

a1._update_transform()

 ↓

mọi object._render()

 ↓

transform chain

```

  

`s2` thay **coordinate transformation**.

  

------------------------------------------------------------------------

  

## 13. Full runtime: kéo `s1`

  

``` text

USER

 ↓

s1

 ↓

p1._update()

 ↓

p1._cal()

 ↓

p1._get_value

 ├── x = d1.points

 └── t = s1.val

 ↓

sin(x + t)

 ↓

p1.y

 ↓

column_stack(x, y)

 ↓

p1.coordinate GỐC

 ↓

p1._render()

 ↓

a1._apply_transform()

 ↓

T1.apply()

 ↓

transformed coordinate

 ↓

p1._set_coor()

 ↓

Matplotlib

```

  

------------------------------------------------------------------------

  

## 14. Full runtime: kéo `s2`

  

``` text

USER

 ↓

s2

 ↓

T1._update()

 ↓

a1._update_transform()

 │

 ├──────────────┐

 ▼              ▼

p1._render()   grid._render()

 │              │

 ▼              ▼

original       original

coordinate     coordinate

 │              │

 ▼              ▼

a1._apply_     a1._apply_

transform()    transform()

 │              │

 ▼              ▼

T1.apply()     T1.apply()

 │              │

 ▼              ▼

new p1         new grid

 │              │

 ▼              ▼

_set_coor()    _set_coor()

 │              │

 └──────┬───────┘

        ▼

    Matplotlib

```

  

`s2` **không tạo data mới**.

  

Nó chỉ làm:

  

> Transform state thay đổi → render lại toàn bộ object trong `a1` từ

> coordinate gốc.

  

------------------------------------------------------------------------

  

## 15. Full architecture

  

``` text

                           DISPLAY

                              │

                ┌─────────────┴─────────────┐

                ▼                           ▼

             points                       axes[]

                                            │

                                            ▼

                                           _ax

                                            │

              ┌─────────────────────────────┼──────────────────────┐

              ▼                             ▼                      ▼

           objects                     transforms[]              build

              │                             │

      ┌───────┼────────┐                    ▼

      ▼       ▼        ▼                _transform

    _plot  _scatter  _slider                │

      │       │        │                    ├── func

      │       │        │                    ├── axis

      │       │        │                    └── control

      │       │        │                         │

      │       │        │                         ▼

      │       │        │                       slider

      │       │        │

      │       │        └── callbacks

      │       │

      └──┬────┘

         │

         ▼

      _dynamic

         │

         ├── update()

         ├── _get_value

         └── _cal()

              │

              ▼

        ORIGINAL DATA

              │

              ▼

      ORIGINAL COORDINATE

              │

              ▼

           _render()

              │

              ▼

      ax._apply_transform()

              │

              ▼

       transform.apply()

              │

              ▼

     TRANSFORMED COORDINATE

              │

              ▼

          _set_coor()

              │

              ▼

          MATPLOTLIB

```

  

------------------------------------------------------------------------

  

## 16. Mental model

  

> \[!tip\] Chỉ cần nhớ 4 dòng này khi quay lại code:

  

``` text

update()     = nối DATA dependency

  

_cal()       = function → dữ liệu

  

coordinate   = tọa độ GỐC

  

_render()    = coordinate gốc

               → transform chain

               → Matplotlib

```

  

Và riêng transform:

  

``` text

slider

  ↓ kích

_transform._update()

  ↓ báo

_ax._update_transform()

  ↓ gọi

object._render()

  ↓ yêu cầu

_ax._apply_transform()

  ↓ tính

_transform.apply()

```

  

> \[!warning\] **Invariant quan trọng:** `self.coordinate` phải luôn giữ

> coordinate gốc.\

> Transform chỉ tạo coordinate mới tạm thời trong `_render()` và gửi nó

> sang Matplotlib; không ghi ngược transformed coordinate vào

> `self.coordinate`.