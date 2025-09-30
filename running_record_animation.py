from moviepy.editor import *
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytesseract
import cv2
import re
import sys
import os

def ensure_directories():
    """필요한 디렉토리들을 생성합니다."""
    os.makedirs("image", exist_ok=True)
    os.makedirs("video", exist_ok=True)

# Tesseract 경로 설정
def setup_tesseract():
    """Tesseract OCR 경로를 자동으로 찾아 설정합니다."""
    common_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME', ''))
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"Tesseract 경로 설정: {path}")
            return True
    
    print("Tesseract OCR을 찾을 수 없습니다.")
    print("다음 중 하나를 수행하세요:")
    print("1. python install_tesseract.py 를 실행하여 Tesseract를 설치하세요")
    print("2. 또는 https://github.com/UB-Mannheim/tesseract/releases 에서 수동으로 설치하세요")
    return False

# 비디오 설정
duration = 2  # 5초 동영상
width, height = 1280, 720  # HD 해상도

# 이미지에서 기록 추출 함수
def extract_record_from_image(image_path):
    """
    이미지에서 러닝 기록을 추출합니다.
    147.1 형태의 숫자를 찾아 반환합니다.
    """
    try:
        # 이미지 읽기
        img = cv2.imread(image_path)
        if img is None:
            print(f"이미지를 읽을 수 없습니다: {image_path}")
            return None
        
        # 그레이스케일 변환
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 이미지 전처리 (노이즈 제거, 대비 향상)
        processed = cv2.GaussianBlur(gray, (3, 3), 0)
        processed = cv2.threshold(processed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        
        # OCR로 텍스트 추출 (한글 처리 개선)
        text = pytesseract.image_to_string(processed, config='--psm 6', lang='eng')
        # 텍스트 정리 (특수문자 및 인코딩 오류 제거)
        text = ''.join(char for char in text if char.isprintable())
        print(f"추출된 텍스트: {text}")
        
        # 숫자 패턴 찾기 (예: 147.1, 12.5, 3:45:30 등)
        # 킬로미터 기록 패턴 (소수점 포함)
        km_pattern = r'(\d+\.\d+)'
        km_matches = re.findall(km_pattern, text)
        
        if km_matches:
            # 가장 큰 숫자를 기록으로 간주 (보통 거리가 가장 큰 숫자)
            record = max([float(match) for match in km_matches])
            print(f"추출된 기록: {record} km")
            return record
        
        # 시간 패턴도 확인 (시:분:초)
        time_pattern = r'(\d{1,2}):(\d{2}):(\d{2})'
        time_matches = re.findall(time_pattern, text)
        
        if time_matches:
            # 시간을 분 단위로 변환
            hours, minutes, seconds = map(int, time_matches[0])
            total_minutes = hours * 60 + minutes + seconds / 60
            print(f"추출된 시간: {hours}:{minutes:02d}:{seconds:02d} = {total_minutes:.1f}분")
            return total_minutes
        
        print("기록을 찾을 수 없습니다.")
        return None
        
    except Exception as e:
        print(f"이미지 처리 중 오류 발생: {e}")
        return None

# PIL을 사용해서 텍스트 이미지 생성 함수
def create_text_image(text, font_size=200):
    # 더 큰 임시 이미지 생성 (변환을 위한 여유 공간)
    temp_width, temp_height = width + 200, height + 200
    temp_img = Image.new('RGB', (temp_width, temp_height), (0, 0, 0))
    draw = ImageDraw.Draw(temp_img)
    
    # Nike Futura Condensed Extra Bold 스타일 폰트 (기울어진 효과 포함)
    nike_fonts = [
        # Futura 계열 (Nike의 실제 폰트) - 최우선
        "C:/Windows/Fonts/futura.ttf",
        "C:/Windows/Fonts/futurab.ttf",          # Futura Bold
        "C:/Windows/Fonts/futurabb.ttf",         # Futura Extra Bold
        "C:/Windows/Fonts/futurait.ttf",         # Futura Italic
        
        # Impact (압축되고 굵음 - Futura Condensed와 유사)
        "C:/Windows/Fonts/impact.ttf",
        
        # Arial Black (굵고 압축된 느낌)
        "C:/Windows/Fonts/ariblk.ttf",
        
        # Helvetica 계열 (Nike에서 자주 사용)
        "C:/Windows/Fonts/HelveticaNeueBold.ttf",
        "C:/Windows/Fonts/helveticaneue.ttf",
        
        # 추가 압축된 굵은 폰트들
        "C:/Windows/Fonts/seguibl.ttf",          # Segoe UI Black
        "C:/Windows/Fonts/segoeuib.ttf",         # Segoe UI Bold
        "C:/Windows/Fonts/arialbd.ttf",          # Arial Bold
        "C:/Windows/Fonts/calibrib.ttf",         # Calibri Bold
        "C:/Windows/Fonts/frankgothic.ttf",      # Franklin Gothic
    ]
    
    font = None
    loaded_font_name = "기본 폰트"
    
    for font_path in nike_fonts:
        try:
            font = ImageFont.truetype(font_path, font_size)
            loaded_font_name = font_path.split('/')[-1].replace('.ttf', '')
            print(f"Nike 스타일 폰트 로드 성공: {loaded_font_name}")
            break
        except:
            continue
    
    # 모든 폰트가 실패하면 기본 폰트 사용
    if font is None:
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()
            loaded_font_name = "시스템 기본 폰트"
            print(f"폰트 로드: {loaded_font_name}")
    
    # 텍스트 크기 계산
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # 임시 이미지에서 중앙 위치 계산
    x = (temp_width - text_width) // 2
    y = (temp_height - text_height) // 2
    
    # Nike Futura Condensed Extra Bold 스타일의 굵은 흰색 텍스트 그리기
    # 메인 텍스트
    draw.text((x, y), text, fill=(255, 255, 255), font=font)
    
    # Extra Bold 효과를 위해 여러 번 그리기
    draw.text((x+1, y), text, fill=(255, 255, 255), font=font)
    draw.text((x, y+1), text, fill=(255, 255, 255), font=font)
    draw.text((x+1, y+1), text, fill=(255, 255, 255), font=font)
    draw.text((x+2, y), text, fill=(255, 255, 255), font=font)
    draw.text((x, y+2), text, fill=(255, 255, 255), font=font)
    
    # Nike 스타일의 기울어진 효과 적용 (약 15도 기울임)
    # 이탤릭 변환을 위한 매트릭스 (shear transformation)
    italic_matrix = (1, -0.2, 0, 0, 1, 0)  # 약간 왼쪽으로 기울임
    temp_img = temp_img.transform(temp_img.size, Image.AFFINE, italic_matrix, Image.BILINEAR)
    
    # 최종 이미지 크기로 크롭하고 중앙 정렬
    crop_x = (temp_width - width) // 2
    crop_y = (temp_height - height) // 2
    final_img = temp_img.crop((crop_x, crop_y, crop_x + width, crop_y + height))
    
    # PIL 이미지를 numpy 배열로 변환
    return np.array(final_img)

# 복잡한 인스타그램 스타일 코드 제거 - 단순하게 거리 숫자만 애니메이션

def create_overlay_animation(target_record, background_image_path="nike.png"):
    """
    visual_analysis.png 기반 정밀 오버레이 애니메이션
    """
    # 배경 이미지 로드
    try:
        background_img = Image.open(background_image_path)
        bg_width, bg_height = background_img.size
        print(f"배경 이미지 크기: {bg_width} x {bg_height}")
    except Exception as e:
        print(f"배경 이미지 로드 실패: {e}")
        return None
    
    # visual_analysis.png 기반 정확한 측정값
    exact_x = 109
    exact_y = 167
    exact_width = 409
    exact_height = 147
    
    print(f"정확한 147.1 위치: ({exact_x}, {exact_y})")
    print(f"정확한 147.1 크기: {exact_width}x{exact_height}")
    
    # 소수점 자릿수 결정 로직
    if target_record >= 100:
        decimal_places = 1  # 0.0 형태
        format_str = "{:.1f}"
    else:
        decimal_places = 2  # 0.00 형태
        format_str = "{:.2f}"
    
    print(f"목표 기록: {target_record}, 소수점: {decimal_places}자리 ({format_str})")
    
    # 배경색 추출 (정밀 분석 결과: 흰색)
    bg_color = (255, 255, 255)
    
    # 정밀 분석 결과 기반 폰트 설정
    font_size = 180  # 145px 높이에 최적화된 크기
    font_path = "C:/Windows/Fonts/impact.ttf"
    
    try:
        font = ImageFont.truetype(font_path, font_size)
        print(f"폰트 로드: {font_path}, 크기: {font_size}")
    except:
        font = ImageFont.load_default()
        print("기본 폰트 사용")
    
    def make_precise_overlay_clip(t):
        # 현재 진행률
        progress = t / duration
        current_number = target_record * progress
        
        # 소수점 자릿수에 따른 텍스트 포맷
        text = format_str.format(current_number)
        
        # 원본 이미지 복사
        frame = background_img.copy()
        draw = ImageDraw.Draw(frame)
        
        # 147.1 영역을 배경색으로 완전히 덮기
        draw.rectangle([exact_x, exact_y, exact_x + exact_width, exact_y + exact_height], 
                      fill=bg_color)
        
        # 텍스트 크기 측정
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # 중앙 정렬 계산
        text_x = exact_x + (exact_width - text_width) // 2
        text_y = exact_y + (exact_height - text_height) // 2
        
        # 검은색 텍스트 그리기 (원본과 동일)
        draw.text((text_x, text_y), text, fill=(0, 0, 0), font=font)
        
        # 굵기 효과 (원본과 동일한 두께)
        for dx in range(2):
            for dy in range(2):
                if dx != 0 or dy != 0:
                    draw.text((text_x + dx, text_y + dy), text, fill=(0, 0, 0), font=font)
        
        # 기울기 효과 제거 (숫자 깨짐 방지)
        # 원본 Nike 이미지도 기울기가 그렇게 심하지 않으므로 일단 제거
        # 필요시 나중에 더 안전한 방식으로 추가
        
        return np.array(frame)
    
    # 애니메이션 클립 생성
    final_clip = VideoClip(make_precise_overlay_clip, duration=duration)
    
    # 결과 영상 저장 (video 폴더에 저장)
    ensure_directories()
    
    decimal_suffix = f"{decimal_places}dp" if decimal_places == 2 else "1dp"
    output_filename = f"video/running_record_{target_record:.{decimal_places}f}km_{decimal_suffix}.mp4"
    print(f"정밀 러닝 기록 애니메이션을 생성하고 있습니다...")
    print(f"배경: {background_image_path}, 기록: {format_str.format(target_record)}")
    
    final_clip.write_videofile(output_filename, 
                              fps=30, 
                              codec='libx264',
                              audio=False)
    
    print(f"완료! {output_filename} 파일이 생성되었습니다.")
    return output_filename

def create_animation(target_record):
    """
    Nike 오버레이 애니메이션 생성 (새로운 기본 방식)
    """
    return create_overlay_animation(target_record)

# 메인 실행 부분
if __name__ == "__main__":
    # 필요한 디렉토리 생성
    ensure_directories()
    
    # Tesseract 설정 (실패해도 계속 진행)
    tesseract_available = setup_tesseract()
    
    # 명령행 인수로 이미지 경로 받기 (기본값: nike.png)
    if len(sys.argv) == 1:
        # 인수가 없으면 nike.png 사용
        image_path = "nike.png"
        print("기본 이미지 nike.png를 사용합니다.")
    elif len(sys.argv) == 2:
        image_path = sys.argv[1]
    else:
        print("사용법: python running_record_animation.py [이미지_경로]")
        print("예시: python running_record_animation.py")
        print("예시: python running_record_animation.py running_record.png")
        sys.exit(1)
    
    # 이미지에서 기록 추출 시도
    record = None
    if tesseract_available:
        try:
            record = extract_record_from_image(image_path)
        except Exception as e:
            print(f"OCR 처리 중 오류 발생: {e}")
    else:
        print("Tesseract OCR을 사용할 수 없습니다.")
    
    if record is None:
        print("이미지에서 기록을 추출할 수 없습니다.")
        print("수동으로 기록을 입력해주세요:")
        try:
            record = float(input("거리 기록 입력 (km, 예: 147.1): "))
        except ValueError:
            print("올바른 숫자를 입력해주세요.")
            sys.exit(1)
    
    # 거리 기록 애니메이션 생성 (0부터 카운팅)
    create_animation(record)
