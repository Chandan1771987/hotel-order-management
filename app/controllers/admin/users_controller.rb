class Admin::UsersController < Admin::BaseController
  def index
    @users = User.order(Arel.sql('approved_at IS NOT NULL'), :email).paginate(page: [params[:page].to_i, 1].max, per_page: 25)
  end

  def update
    user = User.find(params[:id])
    if user == current_user
      redirect_to admin_users_path, alert: "You can't change your own access."
    elsif user.update(user_params)
      redirect_to admin_users_path, notice: "#{user.email} was updated."
    else
      redirect_to admin_users_path, alert: user.errors.full_messages.to_sentence
    end
  end

  def approve
    user = User.find(params[:id])
    user.approve!
    redirect_to admin_users_path, notice: "#{user.email} can now log in."
  end

  private

  def user_params
    params.require(:user).permit(:role, :active)
  end
end
