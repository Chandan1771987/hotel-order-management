require 'test_helper'

class Admin::AccessTest < ActionDispatch::IntegrationTest
  test 'admins can open the admin area' do
    sign_in create_user(role: User::ADMIN)
    get admin_root_path
    assert_response :success
    assert_select 'a.item', 'Admin'
  end

  test 'staff are turned away and do not see the link' do
    sign_in create_user
    get admin_root_path
    assert_redirected_to root_path
    follow_redirect!
    assert_select 'a.item', { text: 'Admin', count: 0 }
  end

  test 'signing up cannot grant the admin role' do
    post user_registration_path, params: { user: { email: 'new@example.com', password: 'example-pass', password_confirmation: 'example-pass', role: 'admin' } }
    assert_equal User::STAFF, User.find_by!(email: 'new@example.com').role
  end

  test 'deactivated users are signed out' do
    user = create_user(role: User::ADMIN)
    sign_in user
    user.update!(active: false)
    get admin_root_path
    assert_redirected_to new_user_session_path
  end
end
