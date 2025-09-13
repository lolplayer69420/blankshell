#!/bin/bash

echo "Installing dependencies"

yay -S --needed < dependencies

echo "Copying dotfiles"

cp -rfb dotfiles/hypr ~/.config
cp -rfb dotfiles/kitty ~/.config
cp -rfb dotfiles/zathura ~/.config

echo "Please enter your desired keyboard layout: "

read keyboard_layout
sed -i "/kb_layout/ s/kb_layout_tmp/$keyboard_layout/" ~/.config/hypr/hyprland.conf

echo "Please enter your desired mouse sensitivity (default = 0): "

read mouse_sensitivity

if [ -z $mouse_sensitivity ]; then
  sed -i "/sensitivity/ s/0/$mouse_sensitivity/" ~/.config/hypr/hyprland.conf
fi

echo "Please enter your desired acceleration profile (leave empty for default): "

read accel_profile

sed -i "/accel_profile/ s/accel_profile_tmp/$accel_profile/"\
  ~/.config/hypr/hyprland.conf

echo "Please enter the path to your desired profile picture: "

read profile_picture_path

cp "$profile_picture_path" ~/.profile_img

echo "Installing files"

sudo cp -rf widgets /usr/bin/widgets/

sudo rm -f /usr/bin/launcher
sudo rm -f /usr/bin/switch-theme

sudo ln -s /usr/bin/widgets/launcher /usr/bin/launcher
sudo ln -s /usr/bin/widgets/switch-theme /usr/bin/switch-theme

