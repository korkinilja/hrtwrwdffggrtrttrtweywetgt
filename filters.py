from PIL import Image, ImageOps, ImageFilter



def invert_image(img: Image.Image) -> Image.Image:

    rgb_img = img.convert("RGB")
    inverted = ImageOps.invert(rgb_img)
    return inverted


def grayscale_image(img: Image.Image) -> Image.Image:

    gray = img.convert("L")
    return gray


def blur_image(img: Image.Image, radius: float = 2.0) -> Image.Image:

    blurred = img.filter(ImageFilter.GaussianBlur(radius=radius))
    return blurred