class Admin::BaseController < ApplicationController
  layout 'admin'

  before_action :require_admin

  private

  def require_admin
    redirect_to root_path, alert: 'Only admins can open that page.' unless current_user.admin?
  end
end
