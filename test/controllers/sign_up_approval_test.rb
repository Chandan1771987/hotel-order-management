require 'test_helper'
require 'rake'

class SignUpApprovalTest < ActionDispatch::IntegrationTest
  def sign_up
    post user_registration_path, params: { user: { email: 'new@example.com', password: 'example-pass', password_confirmation: 'example-pass', approved_at: Time.current } }
    User.find_by!(email: 'new@example.com')
  end

  def log_in(email)
    post user_session_path, params: { user: { email: email, password: 'example-pass' } }
    follow_redirect!
  end

  test 'a new account cannot get in until an admin approves it' do
    user = sign_up
    assert_not user.approved?
    assert_redirected_to new_user_session_path
    follow_redirect!
    assert_select '.positive.message', /once an admin approves/

    log_in user.email
    assert_select '.negative.message', /needs to approve your account/
    get orders_path
    assert_redirected_to new_user_session_path

    admin = create_user(role: User::ADMIN)
    sign_in admin
    get admin_root_path
    assert_select '.info.message', /1 new account waiting/
    get admin_users_path
    assert_select 'tbody tr:first-child', /new@example.com\s+Staff\s+Waiting for approval/
    assert_select "form[action='#{approve_admin_user_path(user)}']", 1
    patch approve_admin_user_path(user)
    sign_out admin

    log_in user.email
    get orders_path
    assert_response :success
  end

  test 'staff cannot approve accounts' do
    user = sign_up
    sign_in create_user
    patch approve_admin_user_path(user)
    assert_not user.reload.approved?
  end

  test 'a deactivated account is told so' do
    log_in create_user(active: false).email
    assert_select '.negative.message', /deactivated/
  end

  test 'resetting the password does not get around approval' do
    user = sign_up
    token = user.send(:set_reset_password_token)
    put user_password_path, params: { user: { reset_password_token: token, password: 'another-pass', password_confirmation: 'another-pass' } }
    get orders_path
    assert_redirected_to new_user_session_path
  end

  test 'the grant task lets the first admin in' do
    user = sign_up
    Rails.application.load_tasks unless Rake::Task.task_defined?('admin:grant')
    capture_io { Rake::Task['admin:grant'].execute(Rake::TaskArguments.new([:email], [user.email])) }
    assert user.reload.admin? && user.active_for_authentication?
  end
end
