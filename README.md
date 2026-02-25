# Insta360 HDR Maker

*(Tiếng Việt bên dưới | English below)*

Một ứng dụng Python với giao diện đồ họa giúp kết hợp các ảnh DNG Raw từ Insta360 thành ảnh panorama EXR 32-bit sắc nét định dạng High Dynamic Range (HDR). Ứng dụng tích hợp nhiều tính năng mạnh mẽ như tự động căn chỉnh, xóa bóng nhờn (de-ghosting), điều chỉnh phơi sáng, làm mượt bầu trời và có hẳn quả cầu kim loại 3D xem trước tương tác.

## Tính năng

- **Kết Hợp Ảnh DNG ra EXR HDR**: Tải các ảnh DNG (phơi sáng khác nhau) và ghép chúng thành một ảnh EXR 32-bit duy nhất bằng thuật toán Debevec.
- **Tự Động Căn Chỉnh (Auto-Alignment)**: Tự động căn chỉnh hình ảnh giúp sửa lỗi rung máy nhẹ trong quá trình chụp các mức sáng khác nhau.
- **Xóa Bóng Nhờn (De-ghosting)**: Loại bỏ hiệu ứng bóng ma ("ghosts") từ các vật thể hay người chuyển động ngang qua cảnh.
- **Công Cụ Xem Trước Tương Tác**: Sử dụng quả cầu kim loại 3D hiển thị thời gian thực để bạn dễ dàng đánh giá môi trường ánh sáng HDRI của mình.
- **Tùy Chỉnh Phơi Sáng & Bầu Trời**: Chỉnh chỉ số EV, tăng cường vùng bóng sáng (Shadow Booster) của mặt trời và làm mượt bầu trời để khắc phục tình trạng bị loang lổ sọc màu ở phần trần.
- **Xuất Hình Ảnh Nhiều Độ Phân Giải**: Chọn xuất file HDRI EXR gốc, hay thu về kích cỡ 8K, 4K, 2K cho nhẹ.
- **Giao Diện Thân Thiện Người Dùng**: Thiết kế chuẩn Dark-mode, trực quan với CustomTkinter.

## Yêu Cầu

- Python 3.8+
- Các thư viện list trong `requirements.txt`

## Cài Đặt & Sử Dụng Ngay (Dành cho người dùng thông thường)

Nếu bạn không biết về lập trình, bạn **chỉ cần tải file Release về, giải nén và chạy** là dùng được ngay, không cần cài đặt Python!

1. Vào mục [Releases](https://github.com/Manh-Huynh-PP/insta360-hdri-maker/releases) ở cột bên phải màn hình GitHub.
2. Tải về file `.zip` mới nhất (ví dụ: `Insta360_HDR_Maker_v19.zip`).
3. Giải nén thư mục ra máy tính của bạn.
4. Chạy file `Insta360_HDR_Maker.exe` (hoặc tên tương tự) bên trong thư mục vừa giải nén để bắt đầu sử dụng.

---

## Cài Đặt (Dành cho lập trình viên/chạy mã nguồn)

Nếu bạn muốn chạy trực tiếp từ mã nguồn:

1. Tải về (Download ZIP) hoặc clone repository này.
2. Cài đặt các thư viện Python được yêu cầu:

```bash
pip install -r requirements.txt
```

## Hướng Dẫn Sử Dụng

### Khởi Chạy Từ Mã Nguồn

Để khởi chạy ứng dụng trực tiếp từ source code, sử dụng file `main.py`:

```bash
python main.py
```

### Cách Sử Dụng Ứng Dụng

1. Bấm nút **Browse Folder** và chọn một thư mục chứa chuỗi ảnh DNG của bạn từ camera Insta360 (ví dụ thường là 3 đến 9 bức ảnh thay đổi sáng).
2. Tích chọn **Merge Options** (Tùy chọn ghép): Khuyên bạn nên bật tắt "Auto Align" (Tự động canh lề) cũng như "De-ghosting" (Xoá bóng ma) tùy tình huống.
3. Bấm nút **Generate HDR Preview**.
4. Khi xử lý xong, bạn có thể điều chỉnh độ phơi sáng (EV), tăng cường độ sáng / vùng sẫm cho viền mặt trời (sun shadow booster) và chỉnh lượng xoá mờ ở viền đỉnh bầu trời để tránh sọc tối. Bạn có thể dùng thanh trượt hoặc gõ trực tiếp số vào.
5. Bạn có thể tương tác xoay góc nhìn của quả cầu 3D xem trước HDRI bằng cách click và kéo trên màn hình hình cầu!
6. Bấm tích chọn các độ phân giải mong muốn để xuất ra (Original, 8K, 4K, hoặc 2K) sau đó bấm **Save EXR File(s)** để kết xuất và lưu file HDRI hoàn chỉnh của bạn!

### Build File Chạy Độc Lập (.exe)

Nếu bạn muốn tạo file thực thi (.exe) độc lập (không cần cài Python nữa để share cho mọi người), có sẵn file hướng dẫn PyInstaller. Mở terminal lên và chạy lệnh:

```bash
pyinstaller Insta360_HDR_Maker.spec
```
hoặc 
```bash
pyinstaller Insta360_HDR_Maker_v19.spec
```

File thực thi (.exe) hoàn chỉnh của bạn sẽ nằm gọn trong thư mục `dist/`.

---

# English

A Python application with a graphical user interface to merge Insta360 DNG raw images into 32-bit EXR High Dynamic Range (HDR) panoramas. It includes features like auto-alignment, de-ghosting, exposure adjustment, sky smoothing, and an interactive 3D metal sphere preview.

## Features

- **DNG to EXR HDR Merging**: Load multiple DNG exposures and merge them into a single 32-bit EXR file using the Debevec algorithm.
- **Auto-Alignment**: Automatically align images to compensate for slight camera movement between shots.
- **De-ghosting**: Remove motion artifacts (ghosts) from moving subjects in the scene.
- **Interactive Preview**: Real-time 3D metal sphere rendering to preview the HDR lighting environment interactively.
- **Exposure & Sky Adjustments**: Tweak EV values, boost sun shadows, and apply smooth gradients to the sky zenith to fix color patchiness.
- **Multi-Resolution Export**: Export the final EXR panorama in Original, 8K, 4K, or 2K resolutions.
- **User-Friendly GUI**: Clean and modern dark-mode interface built with CustomTkinter.

## Requirements

- Python 3.8+
- Requirements listed in `requirements.txt`

## Installation & Quick Start (For normal users)

If you just want to use the app without installing Python, you can **download the standalone executable**:

1. Go to the [Releases](https://github.com/Manh-Huynh-PP/insta360-hdri-maker/releases) section on the right side of the GitHub page.
2. Download the latest `.zip` file (e.g., `Insta360_HDR_Maker_v19.zip`).
3. Extract the folder to your computer.
4. Run the `Insta360_HDR_Maker.exe` application inside the extracted folder. No installation required!

---

## Installation (For running from source code)

1. Clone or download this repository.
2. Install the required Python packages:

```bash
pip install -r requirements.txt
```

## Usage

### Running the App from Source

To launch the application from the source code, run the `main.py` script:

```bash
python main.py
```

### Working with the App

1. Click **Browse Folder** and select a folder containing your sequence of DNG files from an Insta360 camera (e.g., typically 3 to 9 bracketed exposures).
2. Choose your **Merge Options**: Auto Align and De-ghosting are recommended.
3. Click **Generate HDR Preview**.
4. Once processed, you can adjust exposure (EV), sun shadow booster, and the sky edge smoother using the sliders or direct text input on the left panel.
5. You can pan the 3D spherical preview by clicking and dragging on it.
6. Select your desired output resolution(s) and click **Save EXR File(s)** to export the final HDRI.

### Building an Executable

If you wish to compile the script into a standalone executable (.exe), PyInstaller specifications are provided. Depending on the version you wish to build, run:

```bash
pyinstaller Insta360_HDR_Maker.spec
```
or 
```bash
pyinstaller Insta360_HDR_Maker_v19.spec
```

The resulting executable will be located in the `dist/` folder.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author & Support

- **Website**: [manhhuynh.work](https://manhhuynh.work)
- **Gumroad**: [manhdesigns.gumroad.com](https://manhdesigns.gumroad.com/)
